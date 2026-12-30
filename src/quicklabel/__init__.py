"""Desktop YOLO annotation tools."""
from importlib.metadata import version

from .versions import version_parts

__version__ = version("quicklabel")
DISPLAY_VERSION, WINDOWS_VERSION, PRERELEASE = version_parts(__version__)
