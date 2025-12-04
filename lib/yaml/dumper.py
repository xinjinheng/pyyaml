
__all__ = ['BaseDumper', 'SafeDumper', 'Dumper']

from .emitter import *
from .serializer import *
from .representer import *
from .resolver import *
from . import error_config
import sys
import gc

class BaseDumper(Emitter, Serializer, BaseRepresenter, BaseResolver):

    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True,
            chunk_size=1024 * 1024):  # 1MB default chunk size
        Emitter.__init__(self, stream, canonical=canonical,
                indent=indent, width=width,
                allow_unicode=allow_unicode, line_break=line_break)
        Serializer.__init__(self, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags)
        Representer.__init__(self, default_style=default_style,
                default_flow_style=default_flow_style, sort_keys=sort_keys)
        Resolver.__init__(self)
        
        self.chunk_size = chunk_size
        self.current_chunk_size = 0
        self.line_count = 0
    
    def _check_memory_usage(self):
        """Check memory usage and raise error if exceeding limit."""
        if error_config.memory_limit > 0:
            # Get current memory usage
            current_memory = sys.getsizeof(self)
            # Check if we need to run garbage collection
            if self.line_count % 1000 == 0:
                gc.collect()
            # Raise error if memory exceeds limit
            if current_memory > error_config.memory_limit:
                raise YAMLSizeError(
                    "Memory usage exceeds maximum allowed limit",
                    actual_size=current_memory,
                    max_size=error_config.memory_limit
                )
    
    def serialize(self, node):
        """Override serialize to add memory checks."""
        self._check_memory_usage()
        super().serialize(node)
    
    def represent(self, data):
        """Override represent to add memory checks."""
        self._check_memory_usage()
        return super().represent(data)
    
    def emit(self, event):
        """Override emit to add memory checks and chunk tracking."""
        self._check_memory_usage()
        
        # Track line count
        if hasattr(event, 'value') and isinstance(event.value, str):
            self.line_count += event.value.count('\n')
        
        # Track chunk size
        event_size = sys.getsizeof(event)
        self.current_chunk_size += event_size
        
        # If chunk size exceeds limit, flush the stream
        if self.current_chunk_size >= self.chunk_size:
            if hasattr(self.stream, 'flush'):
                self.stream.flush()
            self.current_chunk_size = 0
        
        super().emit(event)

class SafeDumper(BaseDumper):
    """SafeDumper with enhanced memory management and chunking."""
    
    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True,
            chunk_size=1024 * 1024):
        BaseDumper.__init__(self, stream, default_style=default_style,
                default_flow_style=default_flow_style, canonical=canonical,
                indent=indent, width=width, allow_unicode=allow_unicode,
                line_break=line_break, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags, sort_keys=sort_keys,
                chunk_size=chunk_size)

class Dumper(BaseDumper):
    """Dumper with enhanced memory management and chunking."""
    
    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True,
            chunk_size=1024 * 1024):
        BaseDumper.__init__(self, stream, default_style=default_style,
                default_flow_style=default_flow_style, canonical=canonical,
                indent=indent, width=width, allow_unicode=allow_unicode,
                line_break=line_break, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags, sort_keys=sort_keys,
                chunk_size=chunk_size)

