"""ReiOS: a small, cross-platform file-management helper."""
from .core import ro, ReiOS, ReiOSError

__all__ = ["ro", "ReiOS", "ReiOSError"]
__version__ = "0.4.0"

from .parser import transform_source, run_file
