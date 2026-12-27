"""Base class of the transform step."""
from abc import ABC, abstractmethod

from src.utils.logger import get_logger


class BaseTransformer(ABC):
    """Turns extracted data into results: a computation, a simulation, a table or a figure."""

    def __init__(self):
        self.logger = get_logger(type(self).__name__)

    @abstractmethod
    def process_data(self, **kwargs):
        """Return the transformed data. Must be implemented by subclasses."""
