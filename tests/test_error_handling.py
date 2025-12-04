import yaml
import io
import os
import tempfile
import pytest
from unittest.mock import patch, Mock
from yaml.error import (
    YAMLNullPointerException,
    YAMLNetworkError,
    YAMLTimeoutError,
    YAMLRecoverableError,
    YAMLSizeError
)


class TestErrorHandling:
    """Test error handling functionality in PyYAML."""
    
    def test_null_input(self):
        """Test that None input raises YAMLNullPointerException."""
        with pytest.raises(YAMLNullPointerException):
            yaml.load(None, yaml.Loader)
    
    def test_empty_file(self):
        """Test that empty file is handled correctly."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('')
        
        try:
            with open(f.name, 'r') as f:
                result = yaml.load(f, yaml.Loader)
                assert result is None
        finally:
            os.unlink(f.name)
    
    def test_malformed_yaml(self):
        """Test that malformed YAML raises appropriate error."""
        with pytest.raises(yaml.YAMLError):
            yaml.load('invalid: yaml: [', yaml.Loader)
    
    def test_large_file_size(self):
        """Test that files exceeding max size limit raise YAMLSizeError."""
        # Create a large file (1MB over default limit)
        file_size = 101 * 1024 * 1024  # 101MB
        
        with tempfile.NamedTemporaryFile(mode='wb', delete=False) as f:
            f.write(b'a' * file_size)
        
        try:
            # Temporarily set small max file size
            original_max_size = yaml.error_config.max_file_size
            yaml.error_config.max_file_size = 100 * 1024 * 1024  # 100MB
            
            with pytest.raises(YAMLSizeError):
                with open(f.name, 'rb') as f:
                    yaml.load(f, yaml.Loader)
        finally:
            os.unlink(f.name)
            yaml.error_config.max_file_size = original_max_size
    
    def test_network_timeout(self):
        """Test that network timeout raises YAMLTimeoutError."""
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.side_effect = yaml.urllib3.exceptions.TimeoutError()
            
            with pytest.raises(YAMLTimeoutError):
                yaml.constructor.load_yaml_from_url('http://example.com/large.yaml', timeout=1, retry_count=0)
    
    def test_network_connection_error(self):
        """Test that connection error raises YAMLNetworkError."""
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.side_effect = yaml.urllib3.exceptions.ConnectionError()
            
            with pytest.raises(YAMLNetworkError):
                yaml.constructor.load_yaml_from_url('http://example.com/nonexistent', retry_count=0)
    
    def test_http_error_404(self):
        """Test that 404 error raises YAMLNetworkError."""
        mock_response = Mock()
        mock_response.status = 404
        
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.return_value = mock_response
            
            with pytest.raises(YAMLNetworkError):
                yaml.constructor.load_yaml_from_url('http://example.com/nonexistent', retry_count=0)
    
    def test_http_error_500(self):
        """Test that 500 error triggers retry and eventually raises YAMLNetworkError."""
        mock_response = Mock()
        mock_response.status = 500
        
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.return_value = mock_response
            
            with pytest.raises(YAMLNetworkError):
                yaml.constructor.load_yaml_from_url('http://example.com/error', retry_count=2)
                
            # Should have retried 3 times (initial + 2 retries)
            assert mock_request.call_count == 3
    
    def test_invalid_url(self):
        """Test that invalid URL raises YAMLNetworkError."""
        with pytest.raises(YAMLNetworkError):
            yaml.constructor.load_yaml_from_url('ftp://example.com/file.yaml')
    
    def test_memory_limit(self):
        """Test that memory limit is enforced."""
        # Create a large data structure
        large_data = {'data': 'x' * 1024 * 1024}  # 1MB data
        
        # Temporarily set small memory limit
        original_memory_limit = yaml.error_config.memory_limit
        yaml.error_config.memory_limit = 1024  # 1KB
        
        try:
            with pytest.raises(YAMLSizeError):
                yaml.dump(large_data, io.StringIO(), chunk_size=1024)
        finally:
            yaml.error_config.memory_limit = original_memory_limit
    
    def test_chunked_dumping(self):
        """Test that chunked dumping works correctly."""
        # Create a large data structure
        large_data = {'data': 'x' * 1024 * 1024}  # 1MB data
        
        stream = io.StringIO()
        yaml.dump(large_data, stream, chunk_size=1024 * 1024)  # 1MB chunks
        
        # Verify that data was written correctly
        assert len(stream.getvalue()) > 0
    
    def test_state_snapshot(self):
        """Test that state snapshots are taken during parsing."""
        # Create a YAML stream with valid and invalid parts
        yaml_data = '''
        - item1
        - item2
        invalid: yaml: [
        '''
        
        loader = yaml.Loader(yaml_data)
        
        try:
            # Load first two items
            assert loader.get_data() == ['item1', 'item2']
            
            # Try to load invalid part (should fail)
            with pytest.raises(yaml.YAMLError):
                loader.get_data()
            
            # Verify that snapshots were taken
            assert len(loader._state_snapshots) > 0
        finally:
            loader.dispose()
    
    def test_state_rollback(self):
        """Test that state rollback works correctly."""
        # Create a YAML stream with valid and invalid parts
        yaml_data = '''
        - item1
        - item2
        invalid: yaml: [
        '''
        
        loader = yaml.Loader(yaml_data)
        
        try:
            # Load first two items
            assert loader.get_data() == ['item1', 'item2']
            
            # Take a snapshot
            snapshot_count = len(loader._state_snapshots)
            
            # Try to load invalid part (should fail)
            with pytest.raises(yaml.YAMLError):
                loader.get_data()
            
            # Rollback to previous snapshot
            assert loader._rollback_to_snapshot(snapshot_count - 1)
        finally:
            loader.dispose()
    
    def test_environment_config(self):
        """Test that environment variables override default config."""
        # Set environment variables
        os.environ['PYYAML_NETWORK_TIMEOUT'] = '60'
        os.environ['PYYAML_RETRY_COUNT'] = '5'
        os.environ['PYYAML_MAX_SIZE'] = '200MB'
        os.environ['PYYAML_MEMORY_LIMIT'] = '1GB'
        
        # Reload config
        yaml.error_config = yaml.ErrorConfig()
        
        try:
            assert yaml.error_config.network_timeout == 60
            assert yaml.error_config.retry_count == 5
            assert yaml.error_config.max_file_size == 200 * 1024 * 1024
            assert yaml.error_config.memory_limit == 1 * 1024 * 1024 * 1024
        finally:
            # Clean up environment variables
            for key in ['PYYAML_NETWORK_TIMEOUT', 'PYYAML_RETRY_COUNT', 'PYYAML_MAX_SIZE', 'PYYAML_MEMORY_LIMIT']:
                if key in os.environ:
                    del os.environ[key]
            
            # Reset config
            yaml.error_config = yaml.ErrorConfig()
    
    def test_config_update(self):
        """Test that config can be updated dynamically."""
        original_timeout = yaml.error_config.network_timeout
        original_retry_count = yaml.error_config.retry_count
        
        # Update config
        yaml.error_config.update(network_timeout=10, retry_count=1)
        
        assert yaml.error_config.network_timeout == 10
        assert yaml.error_config.retry_count == 1
        
        # Reset config
        yaml.error_config.update(network_timeout=original_timeout, retry_count=original_retry_count)
    
    def test_url_constructor(self):
        """Test that URL constructor works correctly."""
        # Mock successful response
        mock_response = Mock()
        mock_response.status = 200
        mock_response.data = b'key: value'
        
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.return_value = mock_response
            
            # Load YAML with URL tag
            yaml_data = '''
            !url http://example.com/file.yaml
            '''
            
            result = yaml.load(yaml_data, yaml.FullLoader)
            assert result == 'key: value'
    
    def test_error_logging(self):
        """Test that error logging works when configured."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            log_path = f.name
        
        try:
            # Configure error logging
            yaml.error_config.error_log_path = log_path
            
            # Trigger an error
            try:
                yaml.load('invalid: yaml: [', yaml.Loader)
            except yaml.YAMLError:
                pass
            
            # Verify that error was logged
            with open(log_path, 'r') as f:
                log_content = f.read()
                assert 'YAMLError' in log_content
        finally:
            os.unlink(log_path)
            yaml.error_config.error_log_path = None
    
    def test_wrap_yaml_error(self):
        """Test that wrap_yaml_error adds context to errors."""
        # Create a custom exception
        class CustomException(Exception):
            pass
        
        # Wrap the exception
        wrapped = yaml.wrap_yaml_error(CustomException('Test error'))
        
        assert isinstance(wrapped, yaml.MarkedYAMLError)
        assert 'Test error' in str(wrapped)
    
    def test_stream_context_in_error(self):
        """Test that stream context is included in error messages."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
            f.write('invalid: yaml: [')
            file_name = f.name
        
        try:
            with pytest.raises(yaml.MarkedYAMLError) as excinfo:
                with open(file_name, 'r') as f:
                    yaml.load(f, yaml.Loader)
            
            # Verify that file name is in error message
            assert file_name in str(excinfo.value)
        finally:
            os.unlink(file_name)
    
    def test_exponential_backoff(self):
        """Test that exponential backoff is used for retries."""
        mock_response = Mock()
        mock_response.status = 500
        
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.return_value = mock_response
            
            with patch('time.sleep') as mock_sleep:
                try:
                    yaml.constructor.load_yaml_from_url('http://example.com/error', retry_count=2)
                except YAMLNetworkError:
                    pass
                
                # Should have slept twice (for retries 1 and 2)
                assert mock_sleep.call_count == 2
                # Verify exponential backoff (1s, 2s)
                mock_sleep.assert_any_call(1)
                mock_sleep.assert_any_call(2)
    
    def test_max_retry_count(self):
        """Test that max retry count is respected."""
        mock_response = Mock()
        mock_response.status = 500
        
        with patch('urllib3.PoolManager.request') as mock_request:
            mock_request.return_value = mock_response
            
            try:
                yaml.constructor.load_yaml_from_url('http://example.com/error', retry_count=3)
            except YAMLNetworkError:
                pass
            
            # Should have made 4 requests (initial + 3 retries)
            assert mock_request.call_count == 4


if __name__ == '__main__':
    pytest.main([__file__])
