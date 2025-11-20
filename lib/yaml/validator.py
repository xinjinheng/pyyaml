__all__ = ['Validator', 'ValidationError', 'ContextAwareValidator', 'SchemaValidator', 'SchemaValidationError']

from .error import MarkedYAMLError
from .nodes import *
import re
import json
from copy import deepcopy

class ValidationError(MarkedYAMLError):
    pass

class SchemaValidationError(ValidationError):
    """
    Error for schema validation failures.
    """
    def __init__(self, problem, solution, mark=None):
        super().__init__(None, None, f"Schema validation failed: {problem}", mark)
        self.problem = problem
        self.solution = solution

class Validator:
    """
    Base validator class for YAML documents.
    """
    def __init__(self):
        self.rules = {}
        self.context = []
        
    def add_rule(self, path, rule_func, priority=0):
        """
        Add a validation rule for a specific path.
        
        :param path: Path to the node (list of keys/indices)
        :param rule_func: Function that takes (node, context) and returns True/False
        :param priority: Rule priority (higher = more important)
        """
        if tuple(path) not in self.rules:
            self.rules[tuple(path)] = []
        self.rules[tuple(path)].append((priority, rule_func))
        # Sort rules by priority (descending)
        self.rules[tuple(path)].sort(key=lambda x: -x[0])
    
    def validate(self, node, path=None):
        """
        Validate a YAML node.
        
        :param node: YAML node to validate
        :param path: Current path in the document
        """
        if path is None:
            path = []
            
        # Validate current node
        path_tuple = tuple(path)
        if path_tuple in self.rules:
            for priority, rule_func in self.rules[path_tuple]:
                if not rule_func(node, self.context):
                    raise ValidationError(
                        None, None, 
                        f"Validation failed at path {'/'.join(map(str, path))}", 
                        node.start_mark)
        
        # Recursively validate children
        if isinstance(node, MappingNode):
            for key_node, value_node in node.value:
                key = self._construct_scalar(key_node)
                new_path = path + [key]
                
                # Update context for mappings
                if key == 'type':
                    type_value = self._construct_scalar(value_node)
                    self.context.append(f"type:{type_value}")
                    
                self.validate(value_node, new_path)
                
                if key == 'type':
                    self.context.pop()
        
        elif isinstance(node, SequenceNode):
            for idx, child_node in enumerate(node.value):
                new_path = path + [idx]
                self.validate(child_node, new_path)
    
    def _construct_scalar(self, node):
        """
        Construct a scalar value from a node.
        """
        if isinstance(node, ScalarNode):
            return node.value
        return str(node)

class ContextAwareValidator(Validator):
    """
    Context-aware validator that can switch rules based on document context.
    """
    def __init__(self):
        super().__init__()
        self.context_rules = {}
        self.builtin_rules = self._load_builtin_rules()
    
    def _load_builtin_rules(self):
        """
        Load built-in validation rules.
        """
        return {
            'email': lambda node, ctx: re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', node.value) is not None,
            'uuid': lambda node, ctx: re.match(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', node.value) is not None,
            'integer': lambda node, ctx: re.match(r'^[+-]?\d+$', node.value) is not None,
            'float': lambda node, ctx: re.match(r'^[+-]?\d+(\.\d+)?([eE][+-]?\d+)?$', node.value) is not None,
        }
    
    def add_context_rule(self, context_pattern, path, rule_func, priority=0):
        """
        Add a rule that only applies when the context matches a pattern.
        
        :param context_pattern: Context pattern (e.g., "type:user")
        :param path: Path to the node
        :param rule_func: Validation function
        :param priority: Rule priority
        """
        if context_pattern not in self.context_rules:
            self.context_rules[context_pattern] = []
        self.context_rules[context_pattern].append((path, priority, rule_func))
    
    def validate(self, node, path=None):
        """
        Validate with context-aware rules.
        """
        if path is None:
            path = []
            
        # Apply context-specific rules
        for context_pattern, rules in self.context_rules.items():
            if any(context_pattern in ctx for ctx in self.context):
                for rule_path, priority, rule_func in rules:
                    if tuple(rule_path) == tuple(path):
                        if not rule_func(node, self.context):
                            raise ValidationError(
                                None, None, 
                                f"Context-aware validation failed at path {'/'.join(map(str, path))}", 
                                node.start_mark)
        
        # Apply regular rules
        super().validate(node, path)
    
    def add_user_rules(self):
        """
        Add built-in user validation rules.
        """
        # User-specific rules
        self.add_context_rule(
            "type:user",
            ["email"],
            self.builtin_rules["email"],
            priority=10
        )
        
        self.add_context_rule(
            "type:user", 
            ["permissions"],
            lambda node, ctx: isinstance(node, SequenceNode) and all(isinstance(item, ScalarNode) for item in node.value),
            priority=5
        )
    
    def add_device_rules(self):
        """
        Add built-in device validation rules.
        """
        # Device-specific rules
        self.add_context_rule(
            "type:device",
            ["hardware_id"],
            self.builtin_rules["uuid"],
            priority=10
        )
        
        self.add_context_rule(
            "type:device",
            ["firmware_version"],
            lambda node, ctx: re.match(r'^\d+\.\d+\.\d+$', node.value) is not None,
            priority=5
        )
    
    def enable_all_builtin_rules(self):
        """
        Enable all built-in validation rules.
        """
        self.add_user_rules()
        self.add_device_rules()


class SchemaValidator(Validator):
    """
    Schema-based validator that supports JSON Schema validation and automatic repair.
    """
    def __init__(self, schema):
        super().__init__()
        self.schema = self._parse_schema(schema)
        self.repair_log = []  # Track all repairs made
        
    def _parse_schema(self, schema):
        """
        Parse a schema definition.
        Supports both dict and YAML string formats.
        """
        if isinstance(schema, str):
            import yaml
            return yaml.safe_load(schema)
        return deepcopy(schema)
    
    def validate(self, node, path=None, current_schema=None):
        """
        Validate and repair a YAML node against the schema.
        """
        if path is None:
            path = []
        if current_schema is None:
            current_schema = self.schema
        
        # Resolve $ref references
        if '$ref' in current_schema:
            ref_path = current_schema['$ref']
            current_schema = self._resolve_ref(ref_path)
        
        # Get node type
        node_type = node.id if hasattr(node, 'id') else 'scalar'
        
        # Validate type
        self._validate_type(node, current_schema, path)
        
        # Recursively validate children
        if isinstance(node, MappingNode):
            self._validate_mapping(node, current_schema, path)
        elif isinstance(node, SequenceNode):
            self._validate_sequence(node, current_schema, path)
        elif isinstance(node, ScalarNode):
            self._validate_scalar(node, current_schema, path)
    
    def _resolve_ref(self, ref_path):
        """
        Resolve a $ref reference in the schema.
        """
        # Simple JSON Pointer implementation
        if ref_path.startswith('#/'):
            parts = ref_path[2:].split('/')
            schema = self.schema
            for part in parts:
                schema = schema[part]
            return schema
        return ref_path  # For external references, just return as is for now
    
    def _validate_type(self, node, schema, path):
        """
        Validate and repair node type.
        """
        if 'type' not in schema:
            return  # No type constraint
        
        expected_types = schema['type']
        if not isinstance(expected_types, list):
            expected_types = [expected_types]
        
        node_type = node.id
        
        # Map YAML node types to JSON Schema types
        yaml_to_json_types = {
            'scalar': ['string', 'number', 'integer', 'boolean', 'null'],
            'sequence': ['array'],
            'mapping': ['object']
        }
        
        node_json_types = yaml_to_json_types.get(node_type, [node_type])
        
        # Check if node type is compatible
        compatible = any(t in expected_types for t in node_json_types)
        
        if not compatible:
            # Attempt repair
            self._repair_type(node, expected_types, path)
    
    def _repair_type(self, node, expected_types, path):
        """
        Repair node type if possible.
        """
        if isinstance(node, ScalarNode):
            # Attempt to convert scalar type
            value = node.value
            
            for expected_type in expected_types:
                if expected_type == 'integer':
                    try:
                        # Try to convert to integer
                        int_value = int(value)
                        node.value = str(int_value)
                        node.tag = 'tag:yaml.org,2002:int'
                        self.repair_log.append({
                            'path': path,
                            'problem': f"Type mismatch: expected integer, got {node.id}",
                            'solution': f"Converted to integer: {int_value}",
                            'mark': node.start_mark
                        })
                        return
                    except (ValueError, TypeError):
                        continue
                
                elif expected_type == 'number':
                    try:
                        # Try to convert to float
                        float_value = float(value)
                        node.value = str(float_value)
                        node.tag = 'tag:yaml.org,2002:float'
                        self.repair_log.append({
                            'path': path,
                            'problem': f"Type mismatch: expected number, got {node.id}",
                            'solution': f"Converted to float: {float_value}",
                            'mark': node.start_mark
                        })
                        return
                    except (ValueError, TypeError):
                        continue
                
                elif expected_type == 'boolean':
                    # Try to convert to boolean
                    bool_map = {
                        'true': True, 'True': True, 'TRUE': True,
                        'false': False, 'False': False, 'FALSE': False,
                        'yes': True, 'Yes': True, 'YES': True,
                        'no': False, 'No': False, 'NO': False,
                        'on': True, 'On': True, 'ON': True,
                        'off': False, 'Off': False, 'OFF': False
                    }
                    if value in bool_map:
                        node.value = value.lower()
                        node.tag = 'tag:yaml.org,2002:bool'
                        self.repair_log.append({
                            'path': path,
                            'problem': f"Type mismatch: expected boolean, got {node.id}",
                            'solution': f"Converted to boolean: {node.value}",
                            'mark': node.start_mark
                        })
                        return
                
                elif expected_type == 'null':
                    if value in ['', 'null', 'Null', 'NULL', '~']:
                        node.value = ''
                        node.tag = 'tag:yaml.org,2002:null'
                        self.repair_log.append({
                            'path': path,
                            'problem': f"Type mismatch: expected null, got {node.id}",
                            'solution': "Converted to null",
                            'mark': node.start_mark
                        })
                        return
        
        # If repair failed, raise error
        path_str = '/'.join(map(str, path))
        raise SchemaValidationError(
            f"Type mismatch at {path_str}: expected {expected_types}, got {node.id}",
            f"Check the value at {path_str}",
            node.start_mark
        )

    def _validate_mapping(self, node, schema, path):
        """Validate and repair mapping node."""
        if not isinstance(node.value, list):
            node.value = []
        
        # Convert node.value to dict for easier handling
        mapping = {self._construct_scalar(key_node): value_node for key_node, value_node in node.value}
        
        # Handle additionalProperties constraint
        additional_properties = schema.get('additionalProperties', True)
        if additional_properties is False:
            # Remove extra properties not in schema
            if 'properties' in schema:
                allowed_props = set(schema['properties'].keys())
                extra_props = set(mapping.keys()) - allowed_props
                for prop in extra_props:
                    del mapping[prop]
                    self.repair_log.append({
                        'path': path + [prop],
                        'problem': f"Additional property '{prop}' not allowed",
                        'solution': f"Removed extra property",
                        'mark': node.start_mark
                    })
        elif isinstance(additional_properties, dict):
            # Validate extra properties against additionalProperties schema
            if 'properties' in schema:
                allowed_props = set(schema['properties'].keys())
                extra_props = set(mapping.keys()) - allowed_props
                for prop in extra_props:
                    if prop in mapping:
                        prop_node = mapping[prop]
                        self.validate(prop_node, path + [prop], additional_properties)
        
        # Check all properties in schema
        if 'properties' in schema:
            for prop_name, prop_schema in schema['properties'].items():
                if prop_name not in mapping:
                    # Check if default is available
                    if 'default' in prop_schema:
                        default_value = prop_schema['default']
                        # Create appropriate node type for default value
                        if prop_schema.get('type') == 'integer':
                            default_node = ScalarNode(
                                tag='tag:yaml.org,2002:int',
                                value=str(default_value),
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        elif prop_schema.get('type') == 'number':
                            default_node = ScalarNode(
                                tag='tag:yaml.org,2002:float',
                                value=str(default_value),
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        elif prop_schema.get('type') == 'boolean':
                            default_node = ScalarNode(
                                tag='tag:yaml.org,2002:bool',
                                value=str(default_value).lower(),
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        elif prop_schema.get('type') == 'array':
                            default_node = SequenceNode(
                                tag='tag:yaml.org,2002:seq',
                                value=[],
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        elif prop_schema.get('type') == 'object':
                            default_node = MappingNode(
                                tag='tag:yaml.org,2002:map',
                                value=[],
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        else:
                            default_node = ScalarNode(
                                tag='tag:yaml.org,2002:str',
                                value=str(default_value),
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        mapping[prop_name] = default_node
                        self.repair_log.append({
                            'path': path + [prop_name],
                            'problem': f"Missing field '{prop_name}'",
                            'solution': f"Added with default value: {default_value}",
                            'mark': node.start_mark
                        })
                    # Validate existing property
                    else:
                        if prop_name in mapping:
                            value_node = mapping[prop_name]
                            new_path = path + [prop_name]
                            self.validate(value_node, new_path, prop_schema)
        
        # Check required properties
        if 'required' in schema:
            for required_field in schema['required']:
                if required_field not in mapping:
                    if 'properties' in schema and required_field in schema['properties']:
                        prop_schema = schema['properties'][required_field]
                        # Generate type-appropriate default if none provided
                        if 'default' not in prop_schema:
                            if prop_schema.get('type') == 'string':
                                default_value = ""
                            elif prop_schema.get('type') == 'integer':
                                default_value = 0
                            elif prop_schema.get('type') == 'number':
                                default_value = 0.0
                            elif prop_schema.get('type') == 'boolean':
                                default_value = False
                            elif prop_schema.get('type') == 'array':
                                default_value = []
                            elif prop_schema.get('type') == 'object':
                                default_value = {}
                            else:
                                default_value = None
                            
                            # Create appropriate node type for default value
                            if prop_schema.get('type') == 'array':
                                default_node = SequenceNode(
                                    tag='tag:yaml.org,2002:seq',
                                    value=[],
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif prop_schema.get('type') == 'object':
                                default_node = MappingNode(
                                    tag='tag:yaml.org,2002:map',
                                    value=[],
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif prop_schema.get('type') == 'integer':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:int',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif prop_schema.get('type') == 'number':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:float',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif prop_schema.get('type') == 'boolean':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:bool',
                                    value=str(default_value).lower(),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            else:
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:str',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            
                            mapping[required_field] = default_node
                            self.repair_log.append({
                                'path': path + [required_field],
                                'problem': f"Missing required field '{required_field}'",
                                'solution': f"Added with type-based default value: {default_value}",
                                'mark': node.start_mark
                            })
                        else:
                            # Required property missing and no schema definition, raise error
                            path_str = '/'.join(map(str, path + [required_field]))
                            raise SchemaValidationError(
                                f"Missing required property at {path_str}: {required_field}",
                                f"Add the required property {required_field}",
                                node.start_mark
                            )
        
        # Validate each property
        if 'properties' in schema:
            for key, value_node in mapping.items():
                if key in schema['properties']:
                    prop_schema = schema['properties'][key]
                    new_path = path + [key]
                    self.validate(value_node, new_path, prop_schema)
        
        # Convert back to list of tuples
        node.value = [(ScalarNode(tag='tag:yaml.org,2002:str', value=key), value) for key, value in mapping.items()]

    def _validate_sequence(self, node, schema, path):
        """Validate and repair sequence node."""
        if not isinstance(node.value, list):
            node.value = []
        
        if 'items' in schema:
            items_schema = schema['items']
            
            # Validate each item
            for i, item_node in enumerate(node.value):
                self.validate(item_node, path + [i], items_schema)
            
            # Check uniqueItems constraint
            if schema.get('uniqueItems', False) and len(node.value) > 0:
                # Remove duplicate items
                unique_items = []
                seen_values = []
                for item_node in node.value:
                    try:
                        if isinstance(item_node, ScalarNode):
                            item_value = self._construct_scalar(item_node)
                        elif isinstance(item_node, MappingNode):
                            # For mappings, convert to sorted tuple for comparison
                            item_value = tuple(sorted((k.value, v.value) for k, v in item_node.value))
                        elif isinstance(item_node, SequenceNode):
                            # For sequences, convert to tuple for comparison
                            item_value = tuple(self._construct_scalar(n) for n in item_node.value) if item_node.value else ()
                        else:
                            item_value = str(item_node)
                        
                        if item_value not in seen_values:
                            seen_values.append(item_value)
                            unique_items.append(item_node)
                    except Exception as e:
                        # Fallback to string representation if unable to process
                        item_str = str(item_node)
                        if item_str not in seen_values:
                            seen_values.append(item_str)
                            unique_items.append(item_node)
                
                if len(unique_items) != len(node.value):
                    old_len = len(node.value)
                    node.value = unique_items
                    self.repair_log.append({
                        'path': path,
                        'problem': f"Duplicate items found (length {old_len})",
                        'solution': f"Removed duplicates, new length {len(unique_items)}",
                        'mark': node.start_mark
                    })
            
            # Check minItems constraint
            if 'minItems' in schema:
                min_items = schema['minItems']
                if len(node.value) < min_items:
                    # Add default items to reach minItems
                    for i in range(len(node.value), min_items):
                        # Create default item based on schema type
                        if items_schema.get('type') == 'object':
                            default_node = MappingNode(
                                tag='tag:yaml.org,2002:map',
                                value=[],
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                            # Recursively add default properties for object
                            self.validate(default_node, path + [i], items_schema)
                        elif items_schema.get('type') == 'array':
                            default_node = SequenceNode(
                                tag='tag:yaml.org,2002:seq',
                                value=[],
                                start_mark=node.start_mark,
                                end_mark=node.end_mark
                            )
                        else:
                            default_value = items_schema.get('default', '')
                            if items_schema.get('type') == 'integer':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:int',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif items_schema.get('type') == 'number':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:float',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            elif items_schema.get('type') == 'boolean':
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:bool',
                                    value=str(default_value).lower(),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                            else:
                                default_node = ScalarNode(
                                    tag='tag:yaml.org,2002:str',
                                    value=str(default_value),
                                    start_mark=node.start_mark,
                                    end_mark=node.end_mark
                                )
                        
                        node.value.append(default_node)
                        self.repair_log.append({
                            'path': path + [i],
                            'problem': f"Sequence length {len(node.value) - 1} less than minItems {min_items}",
                            'solution': f"Added default item at index {i}",
                            'mark': node.start_mark
                        })
            
            # Check maxItems constraint
            if 'maxItems' in schema:
                max_items = schema['maxItems']
                if len(node.value) > max_items:
                    # Truncate to maxItems
                    old_len = len(node.value)
                    node.value = node.value[:max_items]
                    self.repair_log.append({
                        'path': path,
                        'problem': f"Sequence length {old_len} greater than maxItems {max_items}",
                        'solution': f"Truncated to {max_items} items",
                        'mark': node.start_mark
                    })

    def _validate_scalar(self, node, schema, path):
        """Validate and repair scalar node."""
        value = self._construct_scalar(node)
        expected_type = schema.get('type', 'string')
        
        # Try to convert to expected type
        try:
            converted_value = self._repair_type(value, expected_type)
            if converted_value != value:
                # Update the node with converted value
                if expected_type == 'integer':
                    new_node = ScalarNode(
                        tag='tag:yaml.org,2002:int',
                        value=str(converted_value),
                        start_mark=node.start_mark,
                        end_mark=node.end_mark
                    )
                elif expected_type == 'number':
                    new_node = ScalarNode(
                        tag='tag:yaml.org,2002:float',
                        value=str(converted_value),
                        start_mark=node.start_mark,
                        end_mark=node.end_mark
                    )
                elif expected_type == 'boolean':
                    new_node = ScalarNode(
                        tag='tag:yaml.org,2002:bool',
                        value=str(converted_value).lower(),
                        start_mark=node.start_mark,
                        end_mark=node.end_mark
                    )
                else:
                    new_node = ScalarNode(
                        tag='tag:yaml.org,2002:str',
                        value=str(converted_value),
                        start_mark=node.start_mark,
                        end_mark=node.end_mark
                    )
                node.__dict__.update(new_node.__dict__)
                self.repair_log.append({
                    'path': path,
                    'problem': f"Invalid type: expected {expected_type}, got {type(value).__name__}",
                    'solution': f"Converted to {expected_type}: {converted_value}",
                    'mark': node.start_mark
                })
        except Exception:
            # Failed to convert, raise error
            path_str = '/'.join(map(str, path))
            raise SchemaValidationError(
                f"Invalid type at {path_str}: expected {expected_type}, got {type(value).__name__} for value '{value}'",
                f"Change value to a valid {expected_type}",
                node.start_mark
            )
        
        # Check string constraints
        if expected_type == 'string':
            if 'minLength' in schema and len(value) < schema['minLength']:
                # Pad string to minLength with spaces
                padded_value = value.ljust(schema['minLength'])
                node.value = padded_value
                self.repair_log.append({
                    'path': path,
                    'problem': f"String too short (length {len(value)} < required {schema['minLength']})",
                    'solution': f"Padded with spaces to length {schema['minLength']}: '{padded_value}'",
                    'mark': node.start_mark
                })
            if 'maxLength' in schema and len(value) > schema['maxLength']:
                # Truncate string to maxLength
                truncated_value = value[:schema['maxLength']]
                node.value = truncated_value
                self.repair_log.append({
                    'path': path,
                    'problem': f"String too long (length {len(value)} > allowed {schema['maxLength']})",
                    'solution': f"Truncated to '{truncated_value}'",
                    'mark': node.start_mark
                })
            if 'pattern' in schema:
                import re
                pattern = schema['pattern']
                if not re.match(pattern, value):
                    path_str = '/'.join(map(str, path))
                    raise SchemaValidationError(
                        f"String at {path_str} does not match pattern '{pattern}'",
                        f"Change value to match the pattern",
                        node.start_mark
                )
        
        # Check number constraints
        if expected_type in ['integer', 'number']:
            # Get current value as number
            num_value = float(node.value) if '.' in node.value else int(node.value)
            
            if 'minimum' in schema:
                min_val = schema['minimum']
                if num_value < min_val:
                    # Clamp to minimum
                    clamped_val = min_val
                    node.value = str(clamped_val)
                    node.tag = 'tag:yaml.org,2002:int' if expected_type == 'integer' else 'tag:yaml.org,2002:float'
                    self.repair_log.append({
                        'path': path,
                        'problem': f"Value {num_value} less than minimum allowed {min_val}",
                        'solution': f"Clamped to minimum value {clamped_val}",
                        'mark': node.start_mark
                    })
            
            if 'maximum' in schema:
                max_val = schema['maximum']
                if num_value > max_val:
                    # Clamp to maximum
                    clamped_val = max_val
                    node.value = str(clamped_val)
                    node.tag = 'tag:yaml.org,2002:int' if expected_type == 'integer' else 'tag:yaml.org,2002:float'
                    self.repair_log.append({
                        'path': path,
                        'problem': f"Value {num_value} greater than maximum allowed {max_val}",
                        'solution': f"Clamped to maximum value {clamped_val}",
                        'mark': node.start_mark
                    })
            
            if expected_type == 'integer' and '.' in node.value:
                # Convert float to integer for integer type schema
                int_val = int(float(node.value))
                node.value = str(int_val)
                node.tag = 'tag:yaml.org,2002:int'
                self.repair_log.append({
                    'path': path,
                    'problem': f"Float value {node.value} for integer field",
                    'solution': f"Converted to integer {int_val}",
                    'mark': node.start_mark
                })

    def get_repair_log(self):
        """
        Return the repair log.
        """
        return self.repair_log