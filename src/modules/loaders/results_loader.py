"""Writes results as JSON (and plain text, such as CSV) in the results folder."""
from pathlib import Path

from src.hooks.json_hook import JsonHook
from src.hooks.text_hook import TextHook
from src.utils.base_loader import BaseLoader


class ResultsLoader(BaseLoader):
    def __init__(self, folder):
        super().__init__()
        self.folder = Path(folder)
        self.json_hook, self.text_hook = JsonHook(), TextHook()

    def write(self, data, name):
        """Write `data` as <folder>/<name>.json."""
        return self._register(self.json_hook.write(self.folder / f"{name}.json", data))

    def write_text(self, text, file_name):
        """Write `text` as <folder>/<file_name>."""
        return self._register(self.text_hook.write(self.folder / file_name, text))
