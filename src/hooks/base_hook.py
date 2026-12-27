"""Base class of the hooks: thin connectors to what lives outside the code (here, the file system)."""
from abc import ABC
from pathlib import Path


class BaseHook(ABC):
    """A hook knows how to talk to one kind of external resource and nothing about the pipelines."""

    @staticmethod
    def _prepare(path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
