
__all__ = ['Mark', 'YAMLError', 'MarkedYAMLError', 'YAMLNullPointerException', 'YAMLNetworkError', 'YAMLTimeoutError', 'YAMLRecoverableError', 'YAMLSizeError']

class Mark:

    def __init__(self, name, index, line, column, buffer, pointer):
        self.name = name
        self.index = index
        self.line = line
        self.column = column
        self.buffer = buffer
        self.pointer = pointer

    def get_snippet(self, indent=4, max_length=75):
        if self.buffer is None:
            return None
        head = ''
        start = self.pointer
        while start > 0 and self.buffer[start-1] not in '\0\r\n\x85\u2028\u2029':
            start -= 1
            if self.pointer-start > max_length/2-1:
                head = ' ... '
                start += 5
                break
        tail = ''
        end = self.pointer
        while end < len(self.buffer) and self.buffer[end] not in '\0\r\n\x85\u2028\u2029':
            end += 1
            if end-self.pointer > max_length/2-1:
                tail = ' ... '
                end -= 5
                break
        snippet = self.buffer[start:end]
        return ' '*indent + head + snippet + tail + '\n'  \
                + ' '*(indent+self.pointer-start+len(head)) + '^'

    def __str__(self):
        snippet = self.get_snippet()
        where = "  in \"%s\", line %d, column %d"   \
                % (self.name, self.line+1, self.column+1)
        if snippet is not None:
            where += ":\n"+snippet
        return where

class YAMLError(Exception):
    pass

class MarkedYAMLError(YAMLError):

    def __init__(self, context=None, context_mark=None,
            problem=None, problem_mark=None, note=None):
        self.context = context
        self.context_mark = context_mark
        self.problem = problem
        self.problem_mark = problem_mark
        self.note = note

    def __str__(self):
        lines = []
        if self.context is not None:
            lines.append(self.context)
        if self.context_mark is not None  \
            and (self.problem is None or self.problem_mark is None
                    or self.context_mark.name != self.problem_mark.name
                    or self.context_mark.line != self.problem_mark.line
                    or self.context_mark.column != self.problem_mark.column):
            lines.append(str(self.context_mark))
        if self.problem is not None:
            lines.append(self.problem)
        if self.problem_mark is not None:
            lines.append(str(self.problem_mark))
        if self.note is not None:
            lines.append(self.note)
        return '\n'.join(lines)

class YAMLNullPointerException(MarkedYAMLError):
    """Raised when a null pointer is encountered during YAML parsing"""
    pass

class YAMLNetworkError(YAMLError):
    """Raised when a network error occurs during YAML loading"""
    def __init__(self, message, url=None, retry_count=None):
        self.message = message
        self.url = url
        self.retry_count = retry_count
        super().__init__()

    def __str__(self):
        parts = [self.message]
        if self.url:
            parts.append(f"URL: {self.url}")
        if self.retry_count is not None:
            parts.append(f"Retry count: {self.retry_count}")
        return '\n'.join(parts)

class YAMLTimeoutError(YAMLNetworkError):
    """Raised when a timeout occurs during YAML loading"""
    pass

class YAMLRecoverableError(YAMLError):
    """Raised when a recoverable error occurs during YAML parsing"""
    def __init__(self, message, retryable=True):
        self.message = message
        self.retryable = retryable
        super().__init__()

    def __str__(self):
        return f"{self.message} (retryable: {self.retryable})"

class YAMLSizeError(YAMLError):
    """Raised when a YAML file exceeds the maximum allowed size"""
    def __init__(self, message, actual_size=None, max_size=None):
        self.message = message
        self.actual_size = actual_size
        self.max_size = max_size
        super().__init__()

    def __str__(self):
        parts = [self.message]
        if self.actual_size is not None:
            parts.append(f"Actual size: {self.actual_size}")
        if self.max_size is not None:
            parts.append(f"Max size: {self.max_size}")
        return '\n'.join(parts)

