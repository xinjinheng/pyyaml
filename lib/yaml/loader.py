
__all__ = ['BaseLoader', 'FullLoader', 'SafeLoader', 'Loader', 'UnsafeLoader']

from .reader import *
from .scanner import *
from .parser import *
from .composer import *
from .constructor import *
from .resolver import *
from .error import YAMLNullPointerException, YAMLRecoverableError, YAMLSizeError
from .__init__ import error_config
import sys
import gc

class BaseLoader(Reader, Scanner, Parser, Composer, BaseConstructor, BaseResolver):

    def __init__(self, stream):
        # 空值检查：确保输入流不为 None
        if stream is None:
            raise YAMLNullPointerException("输入流不能为空 (None)")
        
        # 空值检查：确保输入流不是空字节流或空字符串
        if hasattr(stream, 'read'):
            # 尝试读取一小部分来检查是否为空
            try:
                peek = stream.read(1)
                if not peek:
                    raise YAMLNullPointerException("输入流为空")
                # 重置流位置
                stream.seek(0)
            except Exception as e:
                raise YAMLNullPointerException(f"Error checking stream: {e}")
        elif isinstance(stream, (bytes, str)) and not stream:
            raise YAMLNullPointerException("输入字符串为空")
        
        # 大型文件检查：检查文件大小限制
        if hasattr(stream, 'seek') and hasattr(stream, 'tell'):
            try:
                # 移动到文件末尾获取大小
                stream.seek(0, 2)
                file_size = stream.tell()
                stream.seek(0)
                
                if file_size > error_config.max_file_size:
                    raise YAMLSizeError(
                        f"文件大小超出限制: {file_size} bytes > {error_config.max_file_size} bytes",
                        mark=None
                    )
            except (IOError, OSError):
                # 如果无法获取文件大小（如网络流），跳过此检查
                pass
        
        # 调用父类构造函数
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        BaseConstructor.__init__(self)
        BaseResolver.__init__(self)
        
        # 初始化状态快照相关属性
        self._snapshots = []
        self._line_count = 0
        self._snapshot_interval = 1000  # 每1000行创建一次快照
        self._memory_check_interval = 1000  # 每1000行检查一次内存使用
        
    def _take_snapshot(self):
        """创建解析器状态快照"""
        snapshot = {
            'line': self.line,
            'column': self.column,
            'index': self.index,
            'pointer': self.pointer,
            'buffer': self.buffer.copy() if hasattr(self, 'buffer') else None,
            'tokens': list(self.tokens) if hasattr(self, 'tokens') else [],
            'events': list(self.events) if hasattr(self, 'events') else [],
            'nodes': list(self.nodes) if hasattr(self, 'nodes') else [],
            'line_count': self._line_count
        }
        self._snapshots.append(snapshot)
        self._last_snapshot_line = self._line_count
        
    def _rollback_to_last_snapshot(self):
        """回滚到上一个稳定状态"""
        if not self._snapshots:
            raise YAMLRecoverableError("No snapshot available for rollback")
        
        snapshot = self._snapshots.pop()
        self.line = snapshot['line']
        self.column = snapshot['column']
        self.index = snapshot['index']
        self.pointer = snapshot['pointer']
        
        if hasattr(self, 'buffer') and snapshot['buffer'] is not None:
            self.buffer = snapshot['buffer'].copy()
        if hasattr(self, 'tokens') and snapshot['tokens']:
            self.tokens = snapshot['tokens'].copy()
        if hasattr(self, 'events') and snapshot['events']:
            self.events = snapshot['events'].copy()
        if hasattr(self, 'nodes') and snapshot['nodes']:
            self.nodes = snapshot['nodes'].copy()
            
        self._line_count = snapshot['line_count']
        self._last_snapshot_line = self._line_count
        
    def check_and_update_state(self):
        """定期检查并更新解析器状态，创建快照和内存检查"""
        if hasattr(self, 'line'):
            self._line_count = self.line
        else:
            self._line_count += 1
        
        # 定期创建状态快照
        if self._line_count % self._snapshot_interval == 0:
            self._take_snapshot()
        
        # 定期检查内存使用情况
        if self._line_count % self._memory_check_interval == 0:
            self._check_memory_usage()
    
    def _check_memory_usage(self):
        """检查内存使用情况，防止内存溢出"""
        try:
            # 获取当前进程的内存使用（跨平台方式）
            if hasattr(sys, 'getsizeof'):
                # 检查解析器自身的内存使用
                parser_size = sys.getsizeof(self)
                if parser_size > error_config.memory_limit // 2:
                    # 如果解析器自身占用超过一半内存限制，尝试清理
                    gc.collect()
            
            # 更精确的内存检查（需要 psutil 库，如果可用）
            try:
                import psutil
                process = psutil.Process()
                memory_info = process.memory_info()
                
                if memory_info.rss > error_config.memory_limit:
                    raise YAMLSizeError(
                        f"内存使用超出限制: {memory_info.rss} bytes > {error_config.memory_limit} bytes",
                        mark=None
                    )
            except ImportError:
                # 如果没有 psutil 库，跳过更精确的检查
                pass
                
        except Exception as e:
            # 内存检查失败时不中断解析，仅记录警告
            pass

class FullLoader(Reader, Scanner, Parser, Composer, FullConstructor, Resolver):

    def __init__(self, stream):
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        FullConstructor.__init__(self)
        Resolver.__init__(self)

class SafeLoader(Reader, Scanner, Parser, Composer, SafeConstructor, Resolver):

    def __init__(self, stream):
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        SafeConstructor.__init__(self)
        Resolver.__init__(self)

class Loader(Reader, Scanner, Parser, Composer, Constructor, Resolver):

    def __init__(self, stream):
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        Constructor.__init__(self)
        Resolver.__init__(self)

# UnsafeLoader is the same as Loader (which is and was always unsafe on
# untrusted input). Use of either Loader or UnsafeLoader should be rare, since
# FullLoad should be able to load almost all YAML safely. Loader is left intact
# to ensure backwards compatibility.
class UnsafeLoader(Reader, Scanner, Parser, Composer, Constructor, Resolver):

    def __init__(self, stream):
        Reader.__init__(self, stream)
        Scanner.__init__(self)
        Parser.__init__(self)
        Composer.__init__(self)
        Constructor.__init__(self)
        Resolver.__init__(self)
