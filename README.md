PyYAML
======

A full-featured YAML processing framework for Python

## Installation

To install, type `python setup.py install`.

By default, the `setup.py` script checks whether LibYAML is installed and if
so, builds and installs LibYAML bindings.
To skip the check and force installation of LibYAML bindings, use the option
`--with-libyaml`: `python setup.py --with-libyaml install`.
To disable the check and skip building and installing LibYAML bindings, use
`--without-libyaml`: `python setup.py --without-libyaml install`.

When LibYAML bindings are installed, you may use fast LibYAML-based parser and
emitter as follows:

    >>> yaml.load(stream, Loader=yaml.CLoader)
    >>> yaml.dump(data, Dumper=yaml.CDumper)

If you don't trust the input YAML stream, you should use:

    >>> yaml.safe_load(stream)

## Testing

PyYAML includes a comprehensive test suite.
To run the tests, type `python setup.py test`.

## Error Handling and Configuration

PyYAML now includes enhanced error handling and retry mechanisms for improved stability when processing YAML files, especially large files, network streams, and malformed data.

### New Exception Types

- `YAMLNullPointerException`: Raised when attempting to process a null stream or None input
- `YAMLNetworkError`: Raised for network-related errors when loading YAML from URLs
- `YAMLTimeoutError`: Raised when network requests timeout
- `YAMLRecoverableError`: Raised for recoverable errors that can be retried
- `YAMLSizeError`: Raised when files exceed size limits or memory constraints

### Global Configuration

A global configuration object `yaml.error_config` allows you to customize error handling behavior:

```python
import yaml

# Update configuration
yaml.error_config.update(
    network_timeout=30,        # Network request timeout in seconds
    retry_count=3,             # Maximum number of retries for network requests
    max_file_size=100 * 1024 * 1024,  # Maximum file size in bytes (100MB)
    memory_limit=1 * 1024 * 1024 * 1024,  # Memory limit in bytes (1GB)
    error_log_path=None        # Path to error log file (None to disable)
)
```

### Environment Variables

Configuration can also be set via environment variables:

- `PYYAML_NETWORK_TIMEOUT`: Network timeout in seconds
- `PYYAML_RETRY_COUNT`: Maximum number of retries
- `PYYAML_MAX_SIZE`: Maximum file size (e.g., "100MB", "1GB")
- `PYYAML_MEMORY_LIMIT`: Memory limit (e.g., "512MB", "2GB")
- `PYYAML_ERROR_LOG`: Path to error log file

### Network Stream Support

PyYAML now supports loading YAML directly from HTTP/HTTPS URLs:

```python
import yaml

# Load YAML from URL
with open('config.yaml', 'r') as f:
    config = yaml.load(f, yaml.FullLoader)

# Use URL tag in YAML
data = yaml.load('!url http://example.com/config.yaml', yaml.FullLoader)
```

### Large File Handling

- **File size validation**: Automatically checks file size against configured limit
- **Memory protection**: Monitors memory usage during parsing and serialization
- **Chunked processing**: Large data structures are processed in chunks to avoid memory exhaustion

### State Snapshot and Recovery

The Loader class now includes state snapshot functionality that allows it to recover from errors by rolling back to a previous stable state:

```python
import yaml

loader = yaml.Loader(large_yaml_stream)

while True:
    try:
        data = loader.get_data()
        if data is None:
            break
        # Process data
    except yaml.YAMLError:
        # Attempt to recover from error
        if loader._rollback_to_snapshot():
            continue
        raise
```

## Further Information

* For more information, check the
  [PyYAML homepage](https://github.com/yaml/pyyaml).

* [PyYAML tutorial and reference](http://pyyaml.org/wiki/PyYAMLDocumentation).

* Discuss PyYAML with the maintainers on
  Matrix at https://matrix.to/#/#pyyaml:yaml.io or
  IRC #pyyaml irc.libera.chat

* Submit bug reports and feature requests to the
  [PyYAML bug tracker](https://github.com/yaml/pyyaml/issues).

## License

The PyYAML module was written by Kirill Simonov <xi@resolvent.net>.
It is currently maintained by the YAML and Python communities.

PyYAML is released under the MIT license.

See the file LICENSE for more details.
