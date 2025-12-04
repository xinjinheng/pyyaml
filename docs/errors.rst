Error Handling in PyYAML
========================

PyYAML provides a comprehensive error handling system to help you detect and recover from issues when processing YAML files. This document describes the various exception types, their triggers, and recommended handling strategies.


Exception Hierarchy
-------------------

All PyYAML exceptions inherit from the base class ``YAMLError``. The hierarchy is:

.. code-block:: python

    YAMLError
    ├── MarkedYAMLError
    │   ├── YAMLNullPointerException
    │   ├── YAMLNetworkError
    │   ├── YAMLTimeoutError
    │   ├── YAMLRecoverableError
    │   └── YAMLSizeError
    ├── ScannerError
    ├── ParserError
    ├── ConstructorError
    ├── RepresenterError
    ├── EmitterError
    └── ResolverError


Exception Types
---------------

.. _YAMLNullPointerException:

YAMLNullPointerException
~~~~~~~~~~~~~~~~~~~~~~~~

**Triggered when:**
- Attempting to load YAML from a ``None`` value
- Passing a null stream to any of the YAML loading functions
- Processing an empty or null byte stream that results in a null pointer dereference

**Example:**

.. code-block:: python

    import yaml
    
    # This will raise YAMLNullPointerException
    try:
        yaml.load(None, yaml.Loader)
    except yaml.YAMLNullPointerException as e:
        print(f"Null pointer error: {e}")

**Handling Strategy:**
- Always validate input streams before passing them to PyYAML functions
- Check for ``None`` values explicitly before calling loading functions
- Use empty string or empty file objects instead of null values when appropriate

.. _YAMLNetworkError:

YAMLNetworkError
~~~~~~~~~~~~~~~~

**Triggered when:**
- Loading YAML from a URL that doesn't exist (404 Not Found)
- Network connection failures (e.g., DNS resolution errors, connection refused)
- SSL/TLS certificate verification failures
- HTTP 5xx server errors after maximum retries
- Unsupported URL schemes (only HTTP/HTTPS are supported)

**Example:**

.. code-block:: python

    import yaml
    
    # This will raise YAMLNetworkError for non-existent URL
    try:
        yaml.constructor.load_yaml_from_url('http://example.com/nonexistent.yaml')
    except yaml.YAMLNetworkError as e:
        print(f"Network error: {e}")

**Handling Strategy:**
- Validate URLs before attempting to load from them
- Implement fallback mechanisms for network failures
- Consider caching YAML content locally for frequently accessed URLs
- Use appropriate retry strategies (see :ref:`retry-mechanism`)

.. _YAMLTimeoutError:

YAMLTimeoutError
~~~~~~~~~~~~~~~~

**Triggered when:**
- Network requests exceed the configured timeout limit
- Slow network connections prevent timely response
- Server-side processing takes longer than expected

**Example:**

.. code-block:: python

    import yaml
    
    # This will raise YAMLTimeoutError with short timeout
    try:
        yaml.constructor.load_yaml_from_url('http://example.com/large.yaml', timeout=0.1)
    except yaml.YAMLTimeoutError as e:
        print(f"Timeout error: {e}")

**Handling Strategy:**
- Increase timeout for slow networks or large files
- Implement progressive loading for very large files
- Consider asynchronous loading for network-based YAML
- Use appropriate retry strategies

.. _YAMLRecoverableError:

YAMLRecoverableError
~~~~~~~~~~~~~~~~~~~~

**Triggered when:**
- Temporary network failures that can be resolved with retries
- Transient server errors (e.g., 503 Service Unavailable)
- Partial data reception that can be recovered
- Memory pressure issues that may resolve with garbage collection

**Example:**

.. code-block:: python

    import yaml
    
    # This will raise YAMLRecoverableError for recoverable issues
    try:
        yaml.load(large_and_flaky_stream, yaml.Loader)
    except yaml.YAMLRecoverableError as e:
        print(f"Recoverable error: {e}")
        # Can attempt retry

**Handling Strategy:**
- Implement exponential backoff retry mechanisms
- Use circuit breakers for repeated failures
- Consider partial processing when possible
- Monitor system resources (memory, network) when handling

.. _YAMLSizeError:

YAMLSizeError
~~~~~~~~~~~~~

**Triggered when:**
- File size exceeds the configured maximum limit
- Memory usage during parsing/serialization exceeds the configured limit
- Individual YAML documents are too large to process safely
- Chunked processing encounters oversized chunks

**Example:**

.. code-block:: python

    import yaml
    import io
    
    # Create a large data structure
    large_data = {'data': 'x' * 1024 * 1024 * 100}  # 100MB
    
    # This will raise YAMLSizeError if limit is exceeded
    try:
        yaml.error_config.max_file_size = 50 * 1024 * 1024  # 50MB
        yaml.dump(large_data, io.StringIO())
    except yaml.YAMLSizeError as e:
        print(f"Size error: {e}")

**Handling Strategy:**
- Increase size limits if your use case requires processing large files
- Use streaming API for very large YAML files
- Implement chunked processing for large data structures
- Consider compressing YAML files for storage and transmission


Error Handling Best Practices
-----------------------------}

1. **Validate Inputs**
   - Always check for null values before passing to PyYAML functions
   - Validate URLs and file paths before attempting to load
   - Check file sizes before processing large files

2. **Use Appropriate Loaders**
   - Use ``safe_load`` for untrusted YAML input
   - Use ``FullLoader`` only for trusted sources
   - Consider custom loaders for specialized use cases

3. **Implement Retry Mechanisms**
   - Use exponential backoff for network operations
   - Limit maximum retry attempts to avoid infinite loops
   - Add jitter to retry delays to prevent thundering herd

4. **Monitor Resources**
   - Track memory usage when processing large files
   - Monitor network latency for remote YAML sources
   - Set appropriate timeouts for all I/O operations

5. **Log Errors Effectively**
   - Include context information (file name, line number, URL)
   - Log error severity appropriately
   - Consider structured logging for better analysis

6. **Graceful Degradation**
   - Provide fallback data when YAML loading fails
   - Implement partial processing for large documents
   - Alert users to recoverable errors instead of failing silently


Configuration
-------------}

PyYAML's error handling behavior can be configured globally using the ``error_config`` object:

.. code-block:: python

    import yaml
    
    # Default configuration
    yaml.error_config = yaml.ErrorConfig(
        network_timeout=30,        # seconds
        retry_count=3,             # maximum retries
        max_file_size=100 * 1024 * 1024,  # 100MB
        memory_limit=1 * 1024 * 1024 * 1024,  # 1GB
        error_log_path=None        # disable error logging
    )


Environment Variables
~~~~~~~~~~~~~~~~~~~~~}

Configuration can also be set via environment variables:

- ``PYYAML_NETWORK_TIMEOUT``: Network timeout in seconds (default: 30)
- ``PYYAML_RETRY_COUNT``: Maximum number of retries (default: 3)
- ``PYYAML_MAX_SIZE``: Maximum file size (e.g., "100MB", "1GB")
- ``PYYAML_MEMORY_LIMIT``: Memory limit (e.g., "512MB", "2GB")
- ``PYYAML_ERROR_LOG``: Path to error log file (default: None)


Debugging Tips
--------------}

1. **Enable Error Logging**
   - Set ``error_log_path`` to capture detailed error information
   - Include timestamps and context in logs

2. **Use MarkedYAMLError**
   - All custom exceptions inherit from ``MarkedYAMLError``
   - Provides line numbers and context for parsing errors

3. **Inspect Exception Attributes**
   - ``problem``: Short description of the error
   - ``problem_mark``: Mark indicating where the error occurred
   - ``note``: Additional information about the error

4. **Test Edge Cases**
   - Test with empty files and null inputs
   - Test with malformed YAML
   - Test with very large files
   - Test network failure scenarios


Conclusion
----------}

PyYAML's enhanced error handling system provides robust mechanisms for dealing with the challenges of processing YAML files in real-world scenarios. By understanding the different exception types and implementing appropriate handling strategies, you can build more resilient applications that gracefully handle errors and recover when possible.
