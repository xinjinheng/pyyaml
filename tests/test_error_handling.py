import os
import sys
import io
import tempfile
import unittest
from unittest.mock import patch, MagicMock

# 添加当前目录到 Python 路径以便导入 yaml
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from yaml.error import (
    YAMLNullPointerException,
    YAMLNetworkError,
    YAMLTimeoutError,
    YAMLRecoverableError,
    YAMLSizeError
)

class TestErrorHandling(unittest.TestCase):
    """测试 PyYAML 错误处理与重试机制"""
    
    # ------------------------------
    # 空指针异常测试
    # ------------------------------
    
    def test_load_none_stream(self):
        """测试加载 None 作为输入流"""
        with self.assertRaises(YAMLNullPointerException):
            yaml.load(None, yaml.FullLoader)
    
    def test_load_empty_string(self):
        """测试加载空字符串"""
        with self.assertRaises(YAMLNullPointerException):
            yaml.load("", yaml.FullLoader)
    
    def test_load_empty_bytes(self):
        """测试加载空字节流"""
        with self.assertRaises(YAMLNullPointerException):
            yaml.load(b"", yaml.FullLoader)
    
    def test_load_empty_file_object(self):
        """测试加载空文件对象"""
        empty_file = io.StringIO("")
        with self.assertRaises(YAMLNullPointerException):
            yaml.load(empty_file, yaml.FullLoader)
    
    # ------------------------------
    # 网络异常测试
    # ------------------------------
    
    @patch('urllib3.PoolManager.request')
    def test_load_invalid_url(self, mock_request):
        """测试加载无效 URL"""
        mock_request.side_effect = Exception("Invalid URL")
        with self.assertRaises(YAMLNetworkError):
            yaml.load("http://invalid.url/nonexistent.yaml", yaml.FullLoader)
    
    @patch('urllib3.PoolManager.request')
    def test_load_url_timeout(self, mock_request):
        """测试 URL 加载超时"""
        from urllib3.exceptions import TimeoutError
        mock_request.side_effect = TimeoutError("Connection timed out")
        with self.assertRaises(YAMLTimeoutError):
            yaml.load("http://example.com/slow.yaml", yaml.FullLoader)
    
    @patch('urllib3.PoolManager.request')
    def test_load_url_connection_error(self, mock_request):
        """测试 URL 连接错误"""
        from urllib3.exceptions import NewConnectionError
        mock_request.side_effect = NewConnectionError(None, "Connection refused")
        with self.assertRaises(YAMLNetworkError):
            yaml.load("http://example.com/refused.yaml", yaml.FullLoader)
    
    @patch('urllib3.PoolManager.request')
    def test_load_url_5xx_error(self, mock_request):
        """测试 URL 返回 5xx 错误"""
        response = MagicMock()
        response.status = 500
        response.data = b"Internal Server Error"
        mock_request.return_value = response
        with self.assertRaises(YAMLNetworkError):
            yaml.load("http://example.com/server-error.yaml", yaml.FullLoader)
    
    @patch('urllib3.PoolManager.request')
    def test_load_url_404_error(self, mock_request):
        """测试 URL 返回 404 错误"""
        response = MagicMock()
        response.status = 404
        response.data = b"Not Found"
        mock_request.return_value = response
        with self.assertRaises(YAMLNetworkError):
            yaml.load("http://example.com/not-found.yaml", yaml.FullLoader)
    
    # ------------------------------
    # 大型文件处理测试
    # ------------------------------
    
    def test_large_file_size_limit(self):
        """测试文件大小限制"""
        # 创建一个临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.yaml') as f:
            # 写入超过默认大小限制的内容（默认100MB）
            large_content = 'x' * (100 * 1024 * 1024 + 1)
            f.write(large_content.encode('utf-8'))
            temp_filename = f.name
        
        try:
            with open(temp_filename, 'rb') as f:
                with self.assertRaises(YAMLSizeError):
                    yaml.load(f, yaml.FullLoader)
        finally:
            os.unlink(temp_filename)
    
    def test_custom_file_size_limit(self):
        """测试自定义文件大小限制"""
        # 创建一个小文件
        with tempfile.NamedTemporaryFile(delete=False, suffix='.yaml') as f:
            f.write(b'test: data\n')
            temp_filename = f.name
        
        try:
            # 设置非常小的文件大小限制
            original_max_size = yaml.error_config.max_file_size
            yaml.error_config.max_file_size = 10  # 10 bytes
            
            with open(temp_filename, 'rb') as f:
                with self.assertRaises(YAMLSizeError):
                    yaml.load(f, yaml.FullLoader)
            
            # 恢复原始配置
            yaml.error_config.max_file_size = original_max_size
        finally:
            os.unlink(temp_filename)
    
    def test_large_sequence_dumping(self):
        """测试大型序列的分块序列化"""
        # 创建一个包含大量元素的列表
        large_list = [f'item_{i}' for i in range(10000)]
        
        # 使用分块处理进行序列化
        output = io.StringIO()
        yaml.dump(large_list, output)
        
        # 验证输出不为空
        self.assertTrue(len(output.getvalue()) > 0)
    
    def test_large_dict_dumping(self):
        """测试大型字典的分块序列化"""
        # 创建一个包含大量键值对的字典
        large_dict = {f'key_{i}': f'value_{i}' for i in range(10000)}
        
        # 使用分块处理进行序列化
        output = io.StringIO()
        yaml.dump(large_dict, output)
        
        # 验证输出不为空
        self.assertTrue(len(output.getvalue()) > 0)
    
    # ------------------------------
    # 异常恢复测试
    # ------------------------------
    
    def test_state_snapshot_recovery(self):
        """测试状态快照恢复功能"""
        # 创建一个包含有效和无效部分的 YAML
        yaml_content = """
valid_key: valid_value
invalid: [1, 2, 3
another_key: another_value
"""
        
        # 应该能够解析到错误点并抛出异常，但不会崩溃
        try:
            yaml.load(yaml_content, yaml.FullLoader)
            self.fail("Expected exception was not raised")
        except Exception as e:
            # 应该抛出异常，但不是空指针异常
            self.assertNotIsInstance(e, YAMLNullPointerException)
    
    # ------------------------------
    # 配置测试
    # ------------------------------
    
    def test_global_config_update(self):
        """测试全局配置更新"""
        original_timeout = yaml.error_config.network_timeout
        original_retries = yaml.error_config.retry_count
        
        # 更新配置
        yaml.error_config.update(network_timeout=60, retry_count=5)
        
        # 验证配置已更新
        self.assertEqual(yaml.error_config.network_timeout, 60)
        self.assertEqual(yaml.error_config.retry_count, 5)
        
        # 重置配置
        yaml.error_config.reset()
        
        # 验证配置已重置
        self.assertEqual(yaml.error_config.network_timeout, original_timeout)
        self.assertEqual(yaml.error_config.retry_count, original_retries)
    
    def test_environment_variable_config(self):
        """测试环境变量配置"""
        original_timeout = yaml.error_config.network_timeout
        
        # 设置环境变量
        os.environ['PYYAML_NETWORK_TIMEOUT'] = '120'
        
        # 重置配置以读取环境变量
        yaml.error_config.reset()
        
        # 验证配置已更新
        self.assertEqual(yaml.error_config.network_timeout, 120)
        
        # 清理环境变量
        del os.environ['PYYAML_NETWORK_TIMEOUT']
        
        # 重置配置
        yaml.error_config.reset()
        
        # 验证配置已恢复
        self.assertEqual(yaml.error_config.network_timeout, original_timeout)
    
    # ------------------------------
    # 安全加载测试
    # ------------------------------
    
    def test_safe_load_none(self):
        """测试 safe_load 处理 None"""
        with self.assertRaises(YAMLNullPointerException):
            yaml.safe_load(None)
    
    def test_safe_load_empty(self):
        """测试 safe_load 处理空字符串"""
        with self.assertRaises(YAMLNullPointerException):
            yaml.safe_load("")
    
    # ------------------------------
    # 内存保护测试
    # ------------------------------
    
    def test_memory_limit_config(self):
        """测试内存限制配置"""
        original_limit = yaml.error_config.memory_limit
        
        # 设置自定义内存限制
        yaml.error_config.memory_limit = 512 * 1024 * 1024  # 512MB
        
        # 验证配置
        self.assertEqual(yaml.error_config.memory_limit, 512 * 1024 * 1024)
        
        # 重置
        yaml.error_config.memory_limit = original_limit

if __name__ == '__main__':
    unittest.main()