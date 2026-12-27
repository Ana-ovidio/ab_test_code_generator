"""Base class of the load step."""
from abc import ABC, abstractmethod

from src.utils.logger import get_logger


class BaseLoader(ABC):
    """Writes transformed data to its destination and remembers every file it wrote."""

    def __init__(self):
        self.logger = get_logger(type(self).__name__)
        self.written = []

    @abstractmethod
    def write(self, data, **kwargs):
        """Write the data and return the path. Must be implemented by subclasses."""

    def _register(self, path):
        self.written.append(path)
        self.logger.info("wrote %s", path)
        return path
