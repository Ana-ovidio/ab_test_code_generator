"""Base class of every pipeline: extract, transform, validate, load."""
from abc import ABC, abstractmethod

from src.utils.logger import get_logger


class BaseETL(ABC):
    """Abstract pipeline. Each notebook instantiates one subclass and calls the four steps in order."""

    def __init__(self):
        self.logger = get_logger(type(self).__name__)

    @abstractmethod
    def extract(self, **kwargs):
        """Read the inputs of the pipeline and keep them on the instance."""

    @abstractmethod
    def transform(self, **kwargs):
        """Compute the results from the extracted inputs and return them."""

    @abstractmethod
    def validate(self, data, **kwargs):
        """Check the transformed results and return a ValidationReport."""

    @abstractmethod
    def load(self, data, **kwargs):
        """Write the transformed results and return the paths written."""

    def run(self, **kwargs):
        """Run the four steps in order; kwargs go to transform."""
        self.extract()
        data = self.transform(**kwargs)
        self.validate(data)
        self.load(data)
        return data
