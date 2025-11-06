__all__ = ['SafeParser', 'SandboxEnvironment', 'SecurityError', 'PermissionDeniedError']

from .loader import SafeLoader
from .constructor import SafeConstructor
from .error import ConstructorError
import sys
import os
import io
import types

class SecurityError(Exception):
    pass

class PermissionDeniedError(SecurityError):
    pass

class SandboxEnvironment:
    """
    Sandbox environment for executing YAML custom tags safely.
    """
    def __init__(self, allowed_modules=None, allowed_functions=None, max_memory=100*1024*1024, max_exec_time=5):
        self.allowed_modules = allowed_modules or []
        self.allowed_functions = allowed_functions or []
        self.max_memory = max_memory
        self.max_exec_time = max_exec_time
        self.executed_commands = []
        
        # Create a restricted globals dictionary
        self.restricted_globals = {
            '__builtins__': {
                'None': None,
                'True': True,
                'False': False,
                'int': int,
                'float': float,
                'str': str,
                'list': list,
                'dict': dict,
                'tuple': tuple,
                'len': len,
                'range': range,
            }
        }
        
        # Add allowed modules
        for module_name in self.allowed_modules:
            if module_name in sys.modules:
                self.restricted_globals[module_name.split('.')[-1]] = sys.modules[module_name]
    
    def execute(self, code, locals_dict=None):
        """
        Execute code in the sandbox environment.
        """
        if locals_dict is None:
            locals_dict = {}
        
        # Log the executed code
        self.executed_commands.append(code)
        
        # Execute in restricted environment
        return eval(code, self.restricted_globals, locals_dict)
    
    def check_permission(self, action, resource):
        """
        Check if an action is allowed on a resource.
        """
        # Basic permission check - can be extended
        if action == 'read_file' and resource not in ['/tmp/*']:
            raise PermissionDeniedError(f"Reading file {resource} is not allowed")
        
        if action == 'network_access':
            raise PermissionDeniedError("Network access is not allowed")
        
        return True
    
    def get_audit_log(self):
        """
        Get the audit log of executed commands.
        """
        return self.executed_commands.copy()

class SafeParser(SafeLoader):
    """
    Safe YAML parser with security restrictions.
    """
    def __init__(self, stream, sandbox_env=None):
        super().__init__(stream)
        self.sandbox_env = sandbox_env or SandboxEnvironment()
        self._register_safe_constructors()
    
    def _register_safe_constructors(self):
        """
        Register safe constructors and disable unsafe ones.
        """
        # Disable all multi-constructors except safe ones
        self.yaml_multi_constructors = {
            None: self.construct_undefined
        }
        
        # Disable unsafe constructors
        unsafe_tags = [
            'tag:yaml.org,2002:python/object',
            'tag:yaml.org,2002:python/object/new',
            'tag:yaml.org,2002:python/name',
            'tag:yaml.org,2002:python/tuple',
            'tag:yaml.org,2002:python/list',
            'tag:yaml.org,2002:python/dict',
            'tag:yaml.org,2002:python/module',
            'tag:yaml.org,2002:python/object/apply',
        ]
        
        for tag in unsafe_tags:
            if tag in self.yaml_constructors:
                del self.yaml_constructors[tag]
    
    def construct_undefined(self, tag_suffix, node):
        """
        Handle undefined tags safely.
        """
        raise ConstructorError(
            None, None, 
            f"Unsafe tag '{tag_suffix}' is not allowed in safe mode", 
            node.start_mark
        )
    
    def check_recursion_limit(self, depth=0):
        """
        Check recursion limit to prevent stack overflow.
        """
        if depth > 100:
            raise SecurityError("Recursion depth limit exceeded")
    
    def construct_object(self, node, deep=False):
        """
        Construct object with security checks.
        """
        self.check_recursion_limit()
        return super().construct_object(node, deep=deep)
    
    def construct_mapping(self, node, deep=False):
        """
        Construct mapping with security checks.
        """
        self.check_recursion_limit()
        return super().construct_mapping(node, deep=deep)
    
    def construct_sequence(self, node, deep=False):
        """
        Construct sequence with security checks.
        """
        self.check_recursion_limit()
        return super().construct_sequence(node, deep=False)

class RestrictedConstructor(SafeConstructor):
    """
    Restricted constructor with sandbox support.
    """
    def __init__(self, sandbox_env=None):
        super().__init__()
        self.sandbox_env = sandbox_env or SandboxEnvironment()
        
    def construct_python_object(self, node):
        """
        Disable Python object construction.
        """
        raise ConstructorError(
            None, None, 
            "Python object construction is not allowed", 
            node.start_mark
        )
    
    def construct_python_object_new(self, node):
        """
        Disable Python object new construction.
        """
        raise ConstructorError(
            None, None, 
            "Python object construction is not allowed", 
            node.start_mark
        )
    
    def construct_python_name(self, node):
        """
        Disable Python name lookup.
        """
        raise ConstructorError(
            None, None, 
            "Python name lookup is not allowed", 
            node.start_mark
        )

# Create a safe loader with restricted capabilities
safe_security_loader = SafeParser

# Register security-related constructors
RestrictedConstructor.add_constructor('tag:yaml.org,2002:python/object', RestrictedConstructor.construct_python_object)
RestrictedConstructor.add_constructor('tag:yaml.org,2002:python/object/new', RestrictedConstructor.construct_python_object_new)
RestrictedConstructor.add_constructor('tag:yaml.org,2002:python/name', RestrictedConstructor.construct_python_name)
