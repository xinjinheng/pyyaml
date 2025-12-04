
__all__ = ['BaseLoader', 'FullLoader', 'SafeLoader', 'Loader', 'UnsafeLoader']

from .reader import *
from .scanner import *
from .parser import *
from .composer import *
from .constructor import *
from .resolver import *
from .error import YAMLNullPointerException
import sys

class BaseLoader(Reader, Scanner, Parser, Composer, BaseConstructor, BaseResolver):

    def __init__(self, stream):
        # Perform null check on input stream
        if stream is None:
            raise YAMLNullPointerException("Input stream cannot be None")
        
        # Check if stream is empty
        if hasattr(stream, 'read'):
            # Peek at the stream to check if it's empty
            try:
                pos = stream.tell()
                first_char = stream.read(1)
                if not first_char:
                    # Empty stream
                    stream.seek(pos)
                else:
                    stream.seek(pos)
            except (IOError, OSError):
                # Some streams don't support seek/tell, skip empty check
                pass
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        BaseConstructor.__init__(self)
        Resolver.__init__(self)
        
        # Initialize state snapshot storage
        self._state_snapshots = []
        self._line_count = 0
    
    def _take_snapshot(self):
        """Take a snapshot of the current loader state for potential recovery."""
        # Save important state from each component
        snapshot = {
            'reader': {
                'index': self.index,
                'line': self.line,
                'column': self.column,
                'buffer': self.buffer,
                'pointer': self.pointer
            },
            'scanner': {
                'check_tokens': list(self.check_tokens),
                'tokens': list(self.tokens),
                'state': self.state,
                'start_mark': self.start_mark,
                'end_mark': self.end_mark
            },
            'parser': {
                'check_events': list(self.check_events),
                'events': list(self.events),
                'state': self.state,
                'start_mark': self.start_mark,
                'end_mark': self.end_mark
            },
            'composer': {
                'anchors': dict(self.anchors),
                'nodes': list(self.nodes),
                'state': self.state
            },
            'constructor': {
                'anchors': dict(self.anchors),
                'state': self.state
            },
            'line_count': self._line_count
        }
        self._state_snapshots.append(snapshot)
        
        # Keep only the last 10 snapshots to save memory
        if len(self._state_snapshots) > 10:
            self._state_snapshots.pop(0)
    
    def _rollback_to_snapshot(self, snapshot_index=-1):
        """Rollback to a previously saved snapshot."""
        if not self._state_snapshots:
            return False
            
        try:
            snapshot = self._state_snapshots[snapshot_index]
            
            # Restore reader state
            self.index = snapshot['reader']['index']
            self.line = snapshot['reader']['line']
            self.column = snapshot['reader']['column']
            self.buffer = snapshot['reader']['buffer']
            self.pointer = snapshot['reader']['pointer']
            
            # Restore scanner state
            self.check_tokens = list(snapshot['scanner']['check_tokens'])
            self.tokens = list(snapshot['scanner']['tokens'])
            self.state = snapshot['scanner']['state']
            self.start_mark = snapshot['scanner']['start_mark']
            self.end_mark = snapshot['scanner']['end_mark']
            
            # Restore parser state
            self.check_events = list(snapshot['parser']['check_events'])
            self.events = list(snapshot['parser']['events'])
            self.state = snapshot['parser']['state']
            self.start_mark = snapshot['parser']['start_mark']
            self.end_mark = snapshot['parser']['end_mark']
            
            # Restore composer state
            self.anchors = dict(snapshot['composer']['anchors'])
            self.nodes = list(snapshot['composer']['nodes'])
            self.state = snapshot['composer']['state']
            
            # Restore constructor state
            self.anchors = dict(snapshot['constructor']['anchors'])
            self.state = snapshot['constructor']['state']
            
            # Restore line count
            self._line_count = snapshot['line_count']
            
            return True
        except Exception:
            # If rollback fails, clear snapshots and return False
            self._state_snapshots = []
            return False
    
    def get_token(self):
        """Override get_token to take snapshots and count lines."""
        # Take snapshot before processing
        self._take_snapshot()
        
        token = super().get_token()
        
        # Count lines if we got a scalar token
        if hasattr(token, 'value') and isinstance(token.value, str):
            self._line_count += token.value.count('\n')
        
        return token
    
    def get_event(self):
        """Override get_event to take snapshots."""
        # Take snapshot before processing
        self._take_snapshot()
        return super().get_event()
    
    def get_node(self):
        """Override get_node to take snapshots."""
        # Take snapshot before processing
        self._take_snapshot()
        return super().get_node()
    
    def get_data(self):
        """Override get_data to take snapshots."""
        # Take snapshot before processing
        self._take_snapshot()
        return super().get_data()

class FullLoader(BaseLoader):
    """FullLoader with enhanced error handling and state management."""
    pass

class SafeLoader(BaseLoader):
    """SafeLoader with enhanced error handling and state management."""
    pass

class Loader(BaseLoader):
    """Loader with enhanced error handling and state management."""
    pass

# UnsafeLoader is the same as Loader (which is and was always unsafe on
# untrusted input). Use of either Loader or UnsafeLoader should be rare, since
# FullLoad should be able to load almost all YAML safely. Loader is left intact
# to ensure backwards compatibility.
class UnsafeLoader(BaseLoader):
    """UnsafeLoader with enhanced error handling and state management."""
    pass
