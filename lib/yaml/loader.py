
__all__ = ['BaseLoader', 'FullLoader', 'SafeLoader', 'Loader', 'UnsafeLoader']

from .reader import *
from .scanner import *
from .parser import *
from .composer import *
from .constructor import *
from .resolver import *

class BaseLoader(Reader, Scanner, Parser, Composer, BaseConstructor, BaseResolver):

    def __init__(self, stream):
        # 添加空值检查
        if stream is None:
            from .error import YAMLNullPointerException
            raise YAMLNullPointerException("Stream cannot be None")
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        BaseConstructor.__init__(self)
        BaseResolver.__init__(self)
        
        # 初始化状态快照
        self._state_snapshots = []
        
    def save_state(self):
        """保存当前加载器状态"""
        state = {
            'reader': getattr(self, '_reader_state', None),
            'scanner': getattr(self, '_scanner_state', None),
            'parser': getattr(self, '_parser_state', None),
            'composer': getattr(self, '_composer_state', None),
            'constructor': getattr(self, '_constructor_state', None),
        }
        self._state_snapshots.append(state)
        
    def restore_state(self):
        """恢复到上一个保存的状态"""
        if self._state_snapshots:
            state = self._state_snapshots.pop()
            if state['reader'] is not None:
                setattr(self, '_reader_state', state['reader'])
            if state['scanner'] is not None:
                setattr(self, '_scanner_state', state['scanner'])
            if state['parser'] is not None:
                setattr(self, '_parser_state', state['parser'])
            if state['composer'] is not None:
                setattr(self, '_composer_state', state['composer'])
            if state['constructor'] is not None:
                setattr(self, '_constructor_state', state['constructor'])
            return True
        return False

class FullLoader(Reader, Scanner, Parser, Composer, FullConstructor, Resolver):

    def __init__(self, stream):
        # 添加空值检查
        if stream is None:
            from .error import YAMLNullPointerException
            raise YAMLNullPointerException("Stream cannot be None")
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        FullConstructor.__init__(self)
        Resolver.__init__(self)
        
        # 初始化状态快照
        self._state_snapshots = []
        
    def save_state(self):
        """保存当前加载器状态"""
        state = {
            'reader': getattr(self, '_reader_state', None),
            'scanner': getattr(self, '_scanner_state', None),
            'parser': getattr(self, '_parser_state', None),
            'composer': getattr(self, '_composer_state', None),
            'constructor': getattr(self, '_constructor_state', None),
        }
        self._state_snapshots.append(state)
        
    def restore_state(self):
        """恢复到上一个保存的状态"""
        if self._state_snapshots:
            state = self._state_snapshots.pop()
            if state['reader'] is not None:
                setattr(self, '_reader_state', state['reader'])
            if state['scanner'] is not None:
                setattr(self, '_scanner_state', state['scanner'])
            if state['parser'] is not None:
                setattr(self, '_parser_state', state['parser'])
            if state['composer'] is not None:
                setattr(self, '_composer_state', state['composer'])
            if state['constructor'] is not None:
                setattr(self, '_constructor_state', state['constructor'])
            return True
        return False

class SafeLoader(Reader, Scanner, Parser, Composer, SafeConstructor, Resolver):

    def __init__(self, stream):
        # 添加空值检查
        if stream is None:
            from .error import YAMLNullPointerException
            raise YAMLNullPointerException("Stream cannot be None")
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        SafeConstructor.__init__(self)
        Resolver.__init__(self)
        
        # 初始化状态快照
        self._state_snapshots = []
        
    def save_state(self):
        """保存当前加载器状态"""
        state = {
            'reader': getattr(self, '_reader_state', None),
            'scanner': getattr(self, '_scanner_state', None),
            'parser': getattr(self, '_parser_state', None),
            'composer': getattr(self, '_composer_state', None),
            'constructor': getattr(self, '_constructor_state', None),
        }
        self._state_snapshots.append(state)
        
    def restore_state(self):
        """恢复到上一个保存的状态"""
        if self._state_snapshots:
            state = self._state_snapshots.pop()
            if state['reader'] is not None:
                setattr(self, '_reader_state', state['reader'])
            if state['scanner'] is not None:
                setattr(self, '_scanner_state', state['scanner'])
            if state['parser'] is not None:
                setattr(self, '_parser_state', state['parser'])
            if state['composer'] is not None:
                setattr(self, '_composer_state', state['composer'])
            if state['constructor'] is not None:
                setattr(self, '_constructor_state', state['constructor'])
            return True
        return False

class Loader(Reader, Scanner, Parser, Composer, Constructor, Resolver):

    def __init__(self, stream):
        # 添加空值检查
        if stream is None:
            from .error import YAMLNullPointerException
            raise YAMLNullPointerException("Stream cannot be None")
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        Constructor.__init__(self)
        Resolver.__init__(self)
        
        # 初始化状态快照
        self._state_snapshots = []
        
    def save_state(self):
        """保存当前加载器状态"""
        state = {
            'reader': getattr(self, '_reader_state', None),
            'scanner': getattr(self, '_scanner_state', None),
            'parser': getattr(self, '_parser_state', None),
            'composer': getattr(self, '_composer_state', None),
            'constructor': getattr(self, '_constructor_state', None),
        }
        self._state_snapshots.append(state)
        
    def restore_state(self):
        """恢复到上一个保存的状态"""
        if self._state_snapshots:
            state = self._state_snapshots.pop()
            if state['reader'] is not None:
                setattr(self, '_reader_state', state['reader'])
            if state['scanner'] is not None:
                setattr(self, '_scanner_state', state['scanner'])
            if state['parser'] is not None:
                setattr(self, '_parser_state', state['parser'])
            if state['composer'] is not None:
                setattr(self, '_composer_state', state['composer'])
            if state['constructor'] is not None:
                setattr(self, '_constructor_state', state['constructor'])
            return True
        return False

# UnsafeLoader is the same as Loader (which is and was always unsafe on
# untrusted input). Use of either Loader or UnsafeLoader should be rare, since
# FullLoad should be able to load almost all YAML safely. Loader is left intact
# to ensure backwards compatibility.
class UnsafeLoader(Reader, Scanner, Parser, Composer, Constructor, Resolver):

    def __init__(self, stream):
        # 添加空值检查
        if stream is None:
            from .error import YAMLNullPointerException
            raise YAMLNullPointerException("Stream cannot be None")
        
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        Constructor.__init__(self)
        Resolver.__init__(self)
        
        # 初始化状态快照
        self._state_snapshots = []
        
    def save_state(self):
        """保存当前加载器状态"""
        state = {
            'reader': getattr(self, '_reader_state', None),
            'scanner': getattr(self, '_scanner_state', None),
            'parser': getattr(self, '_parser_state', None),
            'composer': getattr(self, '_composer_state', None),
            'constructor': getattr(self, '_constructor_state', None),
        }
        self._state_snapshots.append(state)
        
    def restore_state(self):
        """恢复到上一个保存的状态"""
        if self._state_snapshots:
            state = self._state_snapshots.pop()
            if state['reader'] is not None:
                setattr(self, '_reader_state', state['reader'])
            if state['scanner'] is not None:
                setattr(self, '_scanner_state', state['scanner'])
            if state['parser'] is not None:
                setattr(self, '_parser_state', state['parser'])
            if state['composer'] is not None:
                setattr(self, '_composer_state', state['composer'])
            if state['constructor'] is not None:
                setattr(self, '_constructor_state', state['constructor'])
            return True
        return False
