"""Base class of the extract step."""
from abc import ABC, abstractmethod

from src.utils.logger import get_logger


class BaseExtractor(ABC):
    """Reads or generates the input of a pipeline: a configuration file, saved results or synthetic data."""

    def __init__(self):
        self.logger = get_logger(type(self).__name__)

    @abstractmethod
    def extract(self, **kwargs):
        """Return the extracted data. Must be implemented by subclasses."""
