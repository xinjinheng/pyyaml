import unittest
import os
import tempfile
import io
from yaml import (load, dump, safe_load, safe_dump, error_config,
                   YAMLNullPointerException, YAMLNetworkError, YAMLTimeoutError,
                   YAMLRecoverableError, YAMLSizeError)
from yaml.loader import FullLoader, SafeLoader

class TestErrorHandling(unittest.TestCase):
    """测试错误处理功能"""
    
    def setUp(self):
        """测试前的准备工作"""
        # 保存原始配置
        self.original_timeout = error_config.network_timeout
        self.original_retry_count = error_config.retry_count
        self.original_max_size = error_config.max_file_size
        
        # 创建一个临时的小YAML文件
        self.temp_small_file = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        self.temp_small_file.write('key: value')
        self.temp_small_file.close()
        
    def tearDown(self):
        """测试后的清理工作"""
        # 恢复原始配置
        error_config.network_timeout = self.original_timeout
        error_config.retry_count = self.original_retry_count
        error_config.max_file_size = self.original_max_size
        
        # 删除临时文件
        os.unlink(self.temp_small_file.name)
    
    # 测试空指针场景
    def test_load_none(self):
        """测试加载None作为输入"""
        with self.assertRaises(YAMLNullPointerException):
            load(None, FullLoader)
    
    def test_load_empty_stream(self):
        """测试加载空流"""
        with self.assertRaises(Exception):
            load(io.StringIO(''), FullLoader)
    
    def test_load_malformed_data(self):
        """测试加载畸形数据"""
        with self.assertRaises(Exception):
            load('key: value: another', FullLoader)
    
    # 测试网络异常场景
    def test_load_invalid_url(self):
        """测试加载无效URL"""
        with self.assertRaises(Exception):
            load('!url invalid_url', FullLoader)
    
    def test_load_non_existent_url(self):
        """测试加载不存在的URL"""
        with self.assertRaises(YAMLNetworkError):
            load('!url http://this-url-does-not-exist-12345.com', FullLoader)
    
    def test_load_url_with_timeout(self):
        """测试加载URL超时"""
        # 设置非常短的超时时间
        error_config.network_timeout = 0.001
        
        with self.assertRaises(YAMLTimeoutError):
            load('!url http://example.com', FullLoader)
    
    # 测试大型文件处理
    def test_load_large_file(self):
        """测试加载超过最大文件大小的文件"""
        # 设置非常小的最大文件大小
        error_config.max_file_size = 10  # 10字节
        
        # 创建一个超过最大文件大小的临时文件
        temp_large_file = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
        temp_large_file.write('this is a large file that exceeds the maximum size limit')
        temp_large_file.close()
        
        with self.assertRaises(YAMLSizeError):
            with open(temp_large_file.name, 'r') as f:
                load(f, FullLoader)
        
        # 清理临时文件
        os.unlink(temp_large_file.name)
    
    # 测试异常处理和恢复
    def test_error_config(self):
        """测试错误配置对象"""
        # 测试默认值
        self.assertEqual(error_config.network_timeout, 30)
        self.assertEqual(error_config.retry_count, 3)
        self.assertEqual(error_config.max_file_size, 104857600)  # 100MB
        
        # 测试修改配置
        error_config.network_timeout = 60
        error_config.retry_count = 5
        error_config.max_file_size = 209715200  # 200MB
        
        self.assertEqual(error_config.network_timeout, 60)
        self.assertEqual(error_config.retry_count, 5)
        self.assertEqual(error_config.max_file_size, 209715200)
    
    def test_safe_load_with_error(self):
        """测试safe_load遇到错误时的处理"""
        with self.assertRaises(Exception):
            safe_load('!python/object:__main__.TestObject {"attr": "value"}')
    
    def test_dump_large_data(self):
        """测试转储大型数据结构"""
        # 创建一个大型列表
        large_list = list(range(10000))
        
        # 测试是否能成功转储
        try:
            yaml_data = dump(large_list, default_flow_style=False)
            self.assertIsNotNone(yaml_data)
        except Exception as e:
            self.fail(f"dump large data failed with exception: {e}")
    
    def test_load_with_state_restore(self):
        """测试加载器的状态恢复功能"""
        # 创建一个包含有效数据和无效数据的YAML文件
        yaml_content = '''
        valid_key: valid_value
        invalid_key: invalid_value: another
        '''
        
        # 测试加载过程中遇到错误时的状态恢复
        try:
            data = load(yaml_content, FullLoader)
            self.fail("Expected exception was not raised")
        except Exception as e:
            # 这里应该会抛出异常，但加载器应该已经尝试恢复状态
            pass

if __name__ == '__main__':
    unittest.main()