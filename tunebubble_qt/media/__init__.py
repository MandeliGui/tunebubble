import sys


def create_source(config):
    if sys.platform == "win32":
        from .windows import WindowsSource as Source
    elif sys.platform == "darwin":
        from .macos import MacSource as Source
    else:
        from .linux import LinuxSource as Source
    return Source(config)
