__all__ = ['OperationLog', 'DiffResult', 'Conflict', 'SyncEngine']

from .nodes import *
import json
import hashlib

class OperationLog:
    """
    Operation log for YAML document changes.
    """
    def __init__(self, operation_id, timestamp, user_id, operation_type, path, old_value=None, new_value=None, comment=None):
        self.operation_id = operation_id
        self.timestamp = timestamp
        self.user_id = user_id
        self.operation_type = operation_type  # 'add', 'delete', 'modify', 'comment'
        self.path = path  # List of keys/indices
        self.old_value = old_value
        self.new_value = new_value
        self.comment = comment
        
    def to_dict(self):
        return {
            'operation_id': self.operation_id,
            'timestamp': self.timestamp,
            'user_id': self.user_id,
            'operation_type': self.operation_type,
            'path': self.path,
            'old_value': self.old_value,
            'new_value': self.new_value,
            'comment': self.comment
        }
        
    @classmethod
    def from_dict(cls, data):
        return cls(**data)

class DiffResult:
    """
    Result of a YAML document diff operation.
    """
    def __init__(self):
        self.additions = []
        self.deletions = []
        self.modifications = []
        self.comments = []
    
    def __repr__(self):
        return f"DiffResult(additions={len(self.additions)}, deletions={len(self.deletions)}, modifications={len(self.modifications)}, comments={len(self.comments)})"

class Conflict:
    """
    Conflict between two YAML document versions.
    """
    def __init__(self, path, left_version, right_version, conflict_type='value'):
        self.path = path
        self.left_version = left_version
        self.right_version = right_version
        self.conflict_type = conflict_type  # 'value', 'structure', 'comment'
    
    def __repr__(self):
        return f"Conflict(path={self.path}, type={self.conflict_type})
"

class SyncEngine:
    """
    YAML document synchronization engine with conflict resolution.
    """
    def __init__(self):
        self.operation_logs = []
        self.conflict_resolution_rules = {}
    
    def log_operation(self, log):
        """
        Log a document operation.
        """
        self.operation_logs.append(log)
    
    def diff(self, left_node, right_node, path=None):
        """
        Compute differences between two YAML nodes.
        """
        if path is None:
            path = []
            
        diff = DiffResult()
        
        if isinstance(left_node, MappingNode) and isinstance(right_node, MappingNode):
            left_keys = {self._node_to_key(key_node): idx for idx, (key_node, _) in enumerate(left_node.value)}
            right_keys = {self._node_to_key(key_node): idx for idx, (key_node, _) in enumerate(right_node.value)}
            
            # Deletions
            for key in left_keys:
                if key not in right_keys:
                    diff.deletions.append((path + [key], left_node.value[left_keys[key]][1]))
            
            # Additions
            for key in right_keys:
                if key not in left_keys:
                    diff.additions.append((path + [key], right_node.value[right_keys[key]][1]))
            
            # Modifications
            for key in set(left_keys) & set(right_keys):
                left_val_node = left_node.value[left_keys[key]][1]
                right_val_node = right_node.value[right_keys[key]][1]
                
                if not self._nodes_equal(left_val_node, right_val_node):
                    diff.modifications.append((path + [key], left_val_node, right_val_node))
                
                # Recurse
                sub_diff = self.diff(left_val_node, right_val_node, path + [key])
                diff.additions.extend(sub_diff.additions)
                diff.deletions.extend(sub_diff.deletions)
                diff.modifications.extend(sub_diff.modifications)
        
        elif isinstance(left_node, SequenceNode) and isinstance(right_node, SequenceNode):
            min_len = min(len(left_node.value), len(right_node.value))
            
            # Compare common elements
            for idx in range(min_len):
                if not self._nodes_equal(left_node.value[idx], right_node.value[idx]):
                    diff.modifications.append((path + [idx], left_node.value[idx], right_node.value[idx]))
                
                # Recurse
                sub_diff = self.diff(left_node.value[idx], right_node.value[idx], path + [idx])
                diff.additions.extend(sub_diff.additions)
                diff.deletions.extend(sub_diff.deletions)
                diff.modifications.extend(sub_diff.modifications)
            
            # Deletions (left longer)
            for idx in range(min_len, len(left_node.value)):
                diff.deletions.append((path + [idx], left_node.value[idx]))
            
            # Additions (right longer)
            for idx in range(min_len, len(right_node.value)):
                diff.additions.append((path + [idx], right_node.value[idx]))
        
        elif not self._nodes_equal(left_node, right_node):
            diff.modifications.append((path, left_node, right_node))
        
        return diff
    
    def _node_to_key(self, node):
        """
        Convert a key node to a hashable value.
        """
        if isinstance(node, ScalarNode):
            return node.value
        return str(node)
    
    def _nodes_equal(self, left, right):
        """
        Check if two nodes are equal.
        """
        if type(left) != type(right):
            return False
        
        if isinstance(left, ScalarNode):
            return left.value == right.value and left.tag == right.tag
        
        if isinstance(left, SequenceNode):
            if len(left.value) != len(right.value):
                return False
            for l_item, r_item in zip(left.value, right.value):
                if not self._nodes_equal(l_item, r_item):
                    return False
            return True
        
        if isinstance(left, MappingNode):
            left_dict = {self._node_to_key(k): v for k, v in left.value}
            right_dict = {self._node_to_key(k): v for k, v in right.value}
            
            if set(left_dict.keys()) != set(right_dict.keys()):
                return False
            
            for key in left_dict:
                if not self._nodes_equal(left_dict[key], right_dict[key]):
                    return False
            return True
        
        return False
    
    def merge(self, base_node, left_node, right_node, conflict_resolver=None):
        """
        Merge two YAML nodes with a common base.
        """
        base_left_diff = self.diff(base_node, left_node)
        base_right_diff = self.diff(base_node, right_node)
        
        conflicts = []
        merged_node = self._deep_copy(base_node)
        
        # Apply left changes first
        self._apply_diff(merged_node, base_left_diff)
        
        # Apply right changes and detect conflicts
        for addition in base_right_diff.additions:
            path, value_node = addition
            self._set_node(merged_node, path, value_node)
        
        for deletion in base_right_diff.deletions:
            path, _ = deletion
            self._delete_node(merged_node, path)
        
        for modification in base_right_diff.modifications:
            path, old_val, new_val = modification
            
            # Check if left also modified this path
            left_mod = next((mod for mod in base_left_diff.modifications if mod[0] == path), None)
            if left_mod:
                # Conflict detected
                conflicts.append(Conflict(path, left_mod[2], new_val, conflict_type='value'))
            else:
                self._set_node(merged_node, path, new_val)
        
        return merged_node, conflicts
    
    def _deep_copy(self, node):
        """
        Deep copy a YAML node.
        """
        if isinstance(node, ScalarNode):
            return ScalarNode(node.tag, node.value, node.start_mark, node.end_mark)
        
        if isinstance(node, SequenceNode):
            return SequenceNode(node.tag, [self._deep_copy(item) for item in node.value], node.start_mark, node.end_mark)
        
        if isinstance(node, MappingNode):
            return MappingNode(node.tag, [(self._deep_copy(k), self._deep_copy(v)) for k, v in node.value], node.start_mark, node.end_mark)
        
        return node
    
    def _set_node(self, parent_node, path, value_node):
        """
        Set a node at a specific path.
        """
        if not path:
            return value_node
            
        key = path[0]
        remaining_path = path[1:]
        
        if isinstance(parent_node, MappingNode):
            # Find or create the key
            for i, (key_node, val_node) in enumerate(parent_node.value):
                if self._node_to_key(key_node) == key:
                    if remaining_path:
                        parent_node.value[i] = (key_node, self._set_node(val_node, remaining_path, value_node))
                    else:
                        parent_node.value[i] = (key_node, value_node)
                    return parent_node
            
            # Key not found, add it
            new_key_node = ScalarNode('tag:yaml.org,2002:str', str(key))
            if remaining_path:
                new_val_node = MappingNode('tag:yaml.org,2002:map', [])
                new_val_node = self._set_node(new_val_node, remaining_path, value_node)
            else:
                new_val_node = value_node
            
            parent_node.value.append((new_key_node, new_val_node))
            return parent_node
        
        elif isinstance(parent_node, SequenceNode):
            idx = int(key)
            if idx < len(parent_node.value):
                if remaining_path:
                    parent_node.value[idx] = self._set_node(parent_node.value[idx], remaining_path, value_node)
                else:
                    parent_node.value[idx] = value_node
            else:
                # Pad with empty mappings if needed
                while len(parent_node.value) <= idx:
                    parent_node.value.append(MappingNode('tag:yaml.org,2002:map', []))
                parent_node.value[idx] = value_node
            return parent_node
        
        return parent_node
    
    def _delete_node(self, parent_node, path):
        """
        Delete a node at a specific path.
        """
        if not path:
            return parent_node
            
        key = path[0]
        remaining_path = path[1:]
        
        if isinstance(parent_node, MappingNode):
            for i, (key_node, val_node) in enumerate(parent_node.value):
                if self._node_to_key(key_node) == key:
                    if remaining_path:
                        self._delete_node(val_node, remaining_path)
                    else:
                        del parent_node.value[i]
                    return parent_node
        
        elif isinstance(parent_node, SequenceNode):
            idx = int(key)
            if idx < len(parent_node.value):
                if remaining_path:
                    self._delete_node(parent_node.value[idx], remaining_path)
                else:
                    del parent_node.value[idx]
        
        return parent_node
