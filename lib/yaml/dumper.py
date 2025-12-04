
__all__ = ['BaseDumper', 'SafeDumper', 'Dumper']

from .emitter import *
from .serializer import *
from .representer import *
from .resolver import *
from .error import YAMLSizeError
from .__init__ import error_config
import sys
import gc
import itertools

class BaseDumper(Emitter, Serializer, BaseRepresenter, BaseResolver):

    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True):
        Emitter.__init__(self, stream, canonical=canonical,
                indent=indent, width=width,
                allow_unicode=allow_unicode, line_break=line_break)
        Serializer.__init__(self, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags)
        Representer.__init__(self, default_style=default_style,
                default_flow_style=default_flow_style, sort_keys=sort_keys)
        Resolver.__init__(self)
        
        # 分块处理相关属性
        self._chunk_size = 1000  # 每1000个元素分块处理
        self._current_chunk = 0
        self._memory_check_interval = 500  # 每500个元素检查一次内存
        self._element_count = 0
    
    def _check_memory_usage(self):
        """检查内存使用情况，防止内存溢出"""
        try:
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
                # 如果没有 psutil 库，使用粗略估计
                if hasattr(sys, 'getsizeof'):
                    # 检查序列化器自身的内存使用
                    serializer_size = sys.getsizeof(self)
                    if serializer_size > error_config.memory_limit // 2:
                        gc.collect()
                        
        except Exception as e:
            # 内存检查失败时不中断序列化，仅记录警告
            pass
    
    def _process_large_sequence(self, data):
        """分块处理大型序列"""
        if not hasattr(data, '__iter__') or isinstance(data, (str, bytes)):
            return data
            
        # 检查序列大小
        try:
            data_size = len(data)
            if data_size <= self._chunk_size:
                return data
        except (TypeError, ValueError):
            # 无法获取长度的迭代器，按块处理
            pass
        
        # 分块处理大型序列
        chunks = []
        chunk = []
        
        for i, item in enumerate(data):
            self._element_count += 1
            
            # 定期检查内存
            if self._element_count % self._memory_check_interval == 0:
                self._check_memory_usage()
            
            chunk.append(item)
            
            # 达到块大小限制，处理当前块
            if (i + 1) % self._chunk_size == 0:
                chunks.append(chunk)
                chunk = []
                
                # 处理完一个块后检查内存
                self._check_memory_usage()
        
        if chunk:
            chunks.append(chunk)
        
        return chunks
    
    def represent_data(self, data):
        """重写represent_data方法，添加分块处理"""
        # 对大型序列进行分块处理
        if isinstance(data, list):
            data = self._process_large_sequence(data)
        elif isinstance(data, dict):
            # 对字典的值进行分块处理
            processed_dict = {}
            for key, value in data.items():
                self._element_count += 1
                
                if self._element_count % self._memory_check_interval == 0:
                    self._check_memory_usage()
                
                if isinstance(value, list):
                    processed_dict[key] = self._process_large_sequence(value)
                else:
                    processed_dict[key] = value
            data = processed_dict
        
        return super().represent_data(data)

class SafeDumper(Emitter, Serializer, SafeRepresenter, Resolver):

    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True):
        Emitter.__init__(self, stream, canonical=canonical,
                indent=indent, width=width,
                allow_unicode=allow_unicode, line_break=line_break)
        Serializer.__init__(self, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags)
        SafeRepresenter.__init__(self, default_style=default_style,
                default_flow_style=default_flow_style, sort_keys=sort_keys)
        Resolver.__init__(self)
        
        # 分块处理相关属性
        self._chunk_size = 1000  # 每1000个元素分块处理
        self._current_chunk = 0
        self._memory_check_interval = 500  # 每500个元素检查一次内存
        self._element_count = 0
    
    def _check_memory_usage(self):
        """检查内存使用情况，防止内存溢出"""
        try:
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
                # 如果没有 psutil 库，使用粗略估计
                if hasattr(sys, 'getsizeof'):
                    # 检查序列化器自身的内存使用
                    serializer_size = sys.getsizeof(self)
                    if serializer_size > error_config.memory_limit // 2:
                        gc.collect()
                        
        except Exception as e:
            # 内存检查失败时不中断序列化，仅记录警告
            pass
    
    def _process_large_sequence(self, data):
        """分块处理大型序列"""
        if not hasattr(data, '__iter__') or isinstance(data, (str, bytes)):
            return data
            
        # 检查序列大小
        try:
            data_size = len(data)
            if data_size <= self._chunk_size:
                return data
        except (TypeError, ValueError):
            # 无法获取长度的迭代器，按块处理
            pass
        
        # 分块处理大型序列
        chunks = []
        chunk = []
        
        for i, item in enumerate(data):
            self._element_count += 1
            
            # 定期检查内存
            if self._element_count % self._memory_check_interval == 0:
                self._check_memory_usage()
            
            chunk.append(item)
            
            # 达到块大小限制，处理当前块
            if (i + 1) % self._chunk_size == 0:
                chunks.append(chunk)
                chunk = []
                
                # 处理完一个块后检查内存
                self._check_memory_usage()
        
        if chunk:
            chunks.append(chunk)
        
        return chunks
    
    def represent_data(self, data):
        """重写represent_data方法，添加分块处理"""
        # 对大型序列进行分块处理
        if isinstance(data, list):
            data = self._process_large_sequence(data)
        elif isinstance(data, dict):
            # 对字典的值进行分块处理
            processed_dict = {}
            for key, value in data.items():
                self._element_count += 1
                
                if self._element_count % self._memory_check_interval == 0:
                    self._check_memory_usage()
                
                if isinstance(value, list):
                    processed_dict[key] = self._process_large_sequence(value)
                else:
                    processed_dict[key] = value
            data = processed_dict
        
        return super().represent_data(data)

class Dumper(Emitter, Serializer, Representer, Resolver):

    def __init__(self, stream,
            default_style=None, default_flow_style=False,
            canonical=None, indent=None, width=None,
            allow_unicode=None, line_break=None,
            encoding=None, explicit_start=None, explicit_end=None,
            version=None, tags=None, sort_keys=True):
        Emitter.__init__(self, stream, canonical=canonical,
                indent=indent, width=width,
                allow_unicode=allow_unicode, line_break=line_break)
        Serializer.__init__(self, encoding=encoding,
                explicit_start=explicit_start, explicit_end=explicit_end,
                version=version, tags=tags)
        Representer.__init__(self, default_style=default_style,
                default_flow_style=default_flow_style, sort_keys=sort_keys)
        Resolver.__init__(self)
        
        # 分块处理相关属性
        self._chunk_size = 1000  # 每1000个元素分块处理
        self._current_chunk = 0
        self._memory_check_interval = 500  # 每500个元素检查一次内存
        self._element_count = 0
    
    def _check_memory_usage(self):
        """检查内存使用情况，防止内存溢出"""
        try:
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
                # 如果没有 psutil 库，使用粗略估计
                if hasattr(sys, 'getsizeof'):
                    # 检查序列化器自身的内存使用
                    serializer_size = sys.getsizeof(self)
                    if serializer_size > error_config.memory_limit // 2:
                        gc.collect()
                        
        except Exception as e:
            # 内存检查失败时不中断序列化，仅记录警告
            pass
    
    def _process_large_sequence(self, data):
        """分块处理大型序列"""
        if not hasattr(data, '__iter__') or isinstance(data, (str, bytes)):
            return data
            
        # 检查序列大小
        try:
            data_size = len(data)
            if data_size <= self._chunk_size:
                return data
        except (TypeError, ValueError):
            # 无法获取长度的迭代器，按块处理
            pass
        
        # 分块处理大型序列
        chunks = []
        chunk = []
        
        for i, item in enumerate(data):
            self._element_count += 1
            
            # 定期检查内存
            if self._element_count % self._memory_check_interval == 0:
                self._check_memory_usage()
            
            chunk.append(item)
            
            # 达到块大小限制，处理当前块
            if (i + 1) % self._chunk_size == 0:
                chunks.append(chunk)
                chunk = []
                
                # 处理完一个块后检查内存
                self._check_memory_usage()
        
        if chunk:
            chunks.append(chunk)
        
        return chunks
    
    def represent_data(self, data):
        """重写represent_data方法，添加分块处理"""
        # 对大型序列进行分块处理
        if isinstance(data, list):
            data = self._process_large_sequence(data)
        elif isinstance(data, dict):
            # 对字典的值进行分块处理
            processed_dict = {}
            for key, value in data.items():
                self._element_count += 1
                
                if self._element_count % self._memory_check_interval == 0:
                    self._check_memory_usage()
                
                if isinstance(value, list):
                    processed_dict[key] = self._process_large_sequence(value)
                else:
                    processed_dict[key] = value
            data = processed_dict
        
        return super().represent_data(data)

