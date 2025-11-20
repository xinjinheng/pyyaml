__all__ = ['YAMLOptimizer', 'OptimizationResult']

from .nodes import *
from .dumper import Dumper
from .loader import Loader
import collections
import re

class OptimizationResult:
    """
    Result of YAML document optimization.
    """
    def __init__(self):
        self.optimizations = []
        self.original_size = 0
        self.optimized_size = 0
        self.redundant_nodes_removed = 0
        self.duplicates_merged = 0
        self.anchors_added = 0
    
    def __repr__(self):
        return f"OptimizationResult(original_size={self.original_size}, optimized_size={self.optimized_size}, redundant_nodes_removed={self.redundant_nodes_removed}, duplicates_merged={self.duplicates_merged}, anchors_added={self.anchors_added})"

class YAMLOptimizer:
    """
    YAML document optimizer and refactoring tool.
    """
    def __init__(self):
        self.optimization_rules = []
        self.anchor_counter = 0
        self.anchors = {}
    
    def add_optimization_rule(self, rule_func, priority=0):
        """
        Add an optimization rule.
        """
        self.optimization_rules.append((priority, rule_func))
        self.optimization_rules.sort(key=lambda x: -x[0])
    
    def optimize(self, yaml_data, **kwargs):
        """
        Optimize a YAML document.
        """
        if isinstance(yaml_data, (str, bytes)):
            from yaml import load_all
            documents = list(load_all(yaml_data, Loader=Loader))
        else:
            documents = [yaml_data]
        
        result = OptimizationResult()
        optimized_docs = []
        
        for doc in documents:
            optimized_doc = doc
            
            # Apply all optimization rules
            for priority, rule_func in self.optimization_rules:
                optimized_doc = rule_func(optimized_doc, result, **kwargs)
            
            optimized_docs.append(optimized_doc)
        
        # Convert back to YAML
        from yaml import dump_all
        optimized_yaml = dump_all(optimized_docs, Dumper=Dumper, **kwargs)
        
        result.original_size = len(yaml_data) if isinstance(yaml_data, str) else len(dump_all(documents, Dumper=Dumper))
        result.optimized_size = len(optimized_yaml)
        
        return optimized_yaml, result
    
    def _register_default_rules(self):
        """
        Register default optimization rules.
        """
        # Structure simplification
        self.add_optimization_rule(self._remove_redundant_nodes, priority=10)
        self.add_optimization_rule(self._merge_duplicate_sequences, priority=9)
        
        # Format normalization
        self.add_optimization_rule(self._sort_key_value_pairs, priority=8)
        
        # Performance optimization
        self.add_optimization_rule(self._add_anchors_for_large_sequences, priority=7)
        
        # Readability improvement
        self.add_optimization_rule(self._add_type_comments, priority=6)
    
    def _remove_redundant_nodes(self, data, result, **kwargs):
        """
        Remove redundant nodes (empty mappings, sequences, etc.).
        """
        if isinstance(data, dict):
            new_data = {}
            for key, value in data.items():
                optimized_value = self._remove_redundant_nodes(value, result, **kwargs)
                if optimized_value or (isinstance(optimized_value, (int, float)) and optimized_value == 0):
                    new_data[key] = optimized_value
                else:
                    result.redundant_nodes_removed += 1
            return new_data
        
        elif isinstance(data, list):
            new_data = []
            for item in data:
                optimized_item = self._remove_redundant_nodes(item, result, **kwargs)
                if optimized_item or (isinstance(optimized_item, (int, float)) and optimized_item == 0):
                    new_data.append(optimized_item)
                else:
                    result.redundant_nodes_removed += 1
            return new_data
        
        return data
    
    def _merge_duplicate_sequences(self, data, result, **kwargs):
        """
        Merge duplicate sequences.
        """
        if isinstance(data, dict):
            seen_values = {}
            new_data = {}
            
            for key, value in data.items():
                optimized_value = self._merge_duplicate_sequences(value, result, **kwargs)
                
                if isinstance(optimized_value, list):
                    value_tuple = tuple(optimized_value)
                    if value_tuple in seen_values:
                        # Use reference to existing value
                        new_data[key] = seen_values[value_tuple]
                        result.duplicates_merged += 1
                    else:
                        seen_values[value_tuple] = optimized_value
                        new_data[key] = optimized_value
                else:
                    new_data[key] = optimized_value
            
            return new_data
        
        elif isinstance(data, list):
            return [self._merge_duplicate_sequences(item, result, **kwargs) for item in data]
        
        return data
    
    def _sort_key_value_pairs(self, data, result, **kwargs):
        """
        Sort key-value pairs in mappings.
        """
        if isinstance(data, dict):
            sorted_items = sorted(data.items(), key=lambda x: str(x[0]))
            new_data = {}
            for key, value in sorted_items:
                new_data[key] = self._sort_key_value_pairs(value, result, **kwargs)
            return new_data
        
        elif isinstance(data, list):
            return [self._sort_key_value_pairs(item, result, **kwargs) for item in data]
        
        return data
    
    def _add_anchors_for_large_sequences(self, data, result, **kwargs):
        """
        Add anchors for large sequences to improve performance.
        """
        # This is a placeholder - actual implementation would modify the YAML nodes directly
        return data
    
    def _add_type_comments(self, data, result, **kwargs):
        """
        Add type comments to improve readability.
        """
        # This is a placeholder - actual implementation would modify the YAML nodes with comments
        return data
    
    def refactor_by_field(self, data, group_field, **kwargs):
        """
        Refactor document by grouping nodes by a specific field.
        """
        if not isinstance(data, list):
            return data
        
        grouped = collections.defaultdict(list)
        
        for item in data:
            if isinstance(item, dict) and group_field in item:
                key = item[group_field]
                grouped[key].append(item)
        
        return dict(grouped)
    
    def flatten_structure(self, data, parent_key='', sep='_', **kwargs):
        """
        Flatten a nested YAML structure into a flat dictionary.
        """
        items = []
        
        if isinstance(data, dict):
            for k, v in data.items():
                new_key = f"{parent_key}{sep}{k}" if parent_key else k
                items.extend(self.flatten_structure(v, new_key, sep=sep, **kwargs).items())
        
        elif isinstance(data, list):
            for i, v in enumerate(data):
                new_key = f"{parent_key}{sep}{i}" if parent_key else str(i)
                items.extend(self.flatten_structure(v, new_key, sep=sep, **kwargs).items())
        
        else:
            items.append((parent_key, data))
        
        return dict(items)
    
    def normalize_indentation(self, yaml_str, indent=2, **kwargs):
        """
        Normalize YAML indentation.
        """
        from yaml import load, dump
        data = load(yaml_str, Loader=Loader)
        return dump(data, Dumper=Dumper, indent=indent, **kwargs)
    
    def remove_comments(self, yaml_str, **kwargs):
        """
        Remove comments from YAML string.
        """
        lines = yaml_str.split('\n')
        new_lines = []
        
        for line in lines:
            stripped = line.lstrip()
            if not stripped.startswith('#'):
                # Remove inline comments
                if '#' in line:
                    line = line[:line.index('#')].rstrip()
                if line:
                    new_lines.append(line)
        
        return '\n'.join(new_lines)

# Create a default optimizer with all rules enabled
def get_default_optimizer():
    optimizer = YAMLOptimizer()
    optimizer._register_default_rules()
    return optimizer
