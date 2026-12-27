"""Reads TOML configuration files."""
import tomllib
from pathlib import Path

from src.hooks.base_hook import BaseHook


class ConfigurationError(ValueError):
    """Configuration error, with a message that says what to fix."""


class TomlHook(BaseHook):
    def read(self, path):
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"configuration file not found: {path}")
        with open(path, "rb") as file:
            try:
                return tomllib.load(file)
            except tomllib.TOMLDecodeError as error:
                raise ConfigurationError(f"{path}: invalid TOML ({error})") from error

    @staticmethod
    def section(data, name, source):
        """Return section `name`; clear error if it is missing."""
        if name not in data or not isinstance(data[name], dict):
            raise ConfigurationError(f"{source}: section [{name}] is missing")
        return data[name]

    @staticmethod
    def require_keys(table, keys, source):
        """Check that the section has exactly the expected keys (no fewer, no more)."""
        missing, unknown = sorted(set(keys) - set(table)), sorted(set(table) - set(keys))
        if missing:
            raise ConfigurationError(f"{source}: missing keys {missing}")
        if unknown:
            raise ConfigurationError(f"{source}: unknown keys {unknown}; check the spelling")

    @staticmethod
    def require(condition, message):
        if not condition:
            raise ConfigurationError(message)
