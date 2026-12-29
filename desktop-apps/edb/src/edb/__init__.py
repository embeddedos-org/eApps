"""eDB: Unified Multi-Model Database Ecosystem."""

from importlib.metadata import PackageNotFoundError, version

# pyproject.toml is the only place the version is written.
try:
    __version__ = version("edb")
except PackageNotFoundError:  # run from a source tree that is not installed
    __version__ = "unknown"
