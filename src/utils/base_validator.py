"""Base class of the validate step and the records it produces."""
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field

from src.utils.logger import get_logger


@dataclass(frozen=True)
class CheckResult:
    """One validated item.

    passed is True or False when the item was compared and None when it is only recorded.
    reference says where the expected value comes from (for example, a line of the dissertation text).
    """

    id: str
    description: str
    reference: str
    computed: object
    expected: object
    passed: bool | None
    criterion: str

    def as_record(self):
        return asdict(self)


@dataclass
class ValidationReport:
    """Result of a validation: the list of checks and helpers to read it."""

    name: str
    checks: list = field(default_factory=list)

    @property
    def failed(self):
        return [check.id for check in self.checks if check.passed is False]

    @property
    def compared(self):
        return sum(check.passed is not None for check in self.checks)

    @property
    def is_valid(self):
        return not self.failed

    def extend(self, other):
        self.checks.extend(other.checks)
        return self

    def as_record(self):
        return dict(name=self.name, failed=self.failed, checks=[check.as_record() for check in self.checks])

    def as_table(self):
        """Print one line per check: result, identifier, computed value, expected value and reference."""
        def short(value):
            text = f"{value:.6g}" if isinstance(value, float) else str(value)
            return text if len(text) <= 44 else text[:41] + "..."

        marks = {True: "ok", False: "FAILED", None: "recorded"}
        for check in self.checks:
            print(f"{marks[check.passed]:<9}{check.id:<46}{short(check.computed):<46}{short(check.expected):<34}"
                  f"{check.reference}")

    def summary(self):
        return f"{self.name}: {len(self.checks)} checks, {self.compared} compared, {len(self.failed)} failed"

    def raise_if_failed(self):
        if self.failed:
            raise ValueError(f"{self.name}: checks that do not match: {self.failed}")


class BaseValidator(ABC):
    """Checks transformed data against rules and returns a ValidationReport."""

    def __init__(self):
        self.logger = get_logger(type(self).__name__)

    @abstractmethod
    def validate(self, data, **kwargs):
        """Return a ValidationReport. Must be implemented by subclasses."""
