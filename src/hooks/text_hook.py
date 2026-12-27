"""Writes text files in UTF-8."""
from src.hooks.base_hook import BaseHook


class TextHook(BaseHook):
    def write(self, path, text):
        path = self._prepare(path)
        path.write_text(text, encoding="utf-8")
        return path
