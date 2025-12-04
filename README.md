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

PyYAML now includes enhanced error handling and configuration options to improve stability
when processing large YAML files, network streams, and异常数据.

### Configuration

PyYAML provides a global configuration object `yaml.error_config` with the following settings:

- `network_timeout`: Network timeout in seconds (default: 30)
- `retry_count`: Maximum number of retries for network operations (default: 3)
- `max_file_size`: Maximum file size in bytes (default: 104857600 = 100MB)
- `memory_limit`: Memory limit in bytes (default: 268435456 = 256MB)
- `error_log_path`: Path to error log file (default: None)

Configuration can also be set via environment variables:

- `PYYAML_NETWORK_TIMEOUT`: Overrides `network_timeout`
- `PYYAML_RETRY_COUNT`: Overrides `retry_count`
- `PYYAML_MAX_SIZE`: Overrides `max_file_size`
- `PYYAML_MEMORY_LIMIT`: Overrides `memory_limit`
- `PYYAML_ERROR_LOG`: Overrides `error_log_path`

### Custom Exceptions

PyYAML now includes the following custom exception types:

- `YAMLNullPointerException`: Raised when a null pointer is encountered during YAML parsing
- `YAMLNetworkError`: Raised when a network error occurs during YAML loading
- `YAMLTimeoutError`: Raised when a timeout occurs during YAML loading (subclass of `YAMLNetworkError`)
- `YAMLRecoverableError`: Raised when a recoverable error occurs during YAML parsing
- `YAMLSizeError`: Raised when a YAML file exceeds the maximum allowed size

### Network URL Loading

PyYAML now supports loading YAML content directly from HTTP/HTTPS URLs using the `!url` tag:

```python
import yaml

# Load YAML from a URL
data = yaml.load('!url https://example.com/data.yaml', yaml.FullLoader)
print(data)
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
