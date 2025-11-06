__all__ = ['Validator', 'ValidationError', 'ContextAwareValidator']

from .error import MarkedYAMLError
from .nodes import *
import re

class ValidationError(MarkedYAMLError):
    pass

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
