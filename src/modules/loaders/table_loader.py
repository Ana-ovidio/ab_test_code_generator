"""Writes LaTeX tables in the tables folder."""
from pathlib import Path

from src.hooks.text_hook import TextHook
from src.utils.base_loader import BaseLoader


class TableLoader(BaseLoader):
    def __init__(self, folder):
        super().__init__()
        self.folder = Path(folder)
        self.hook = TextHook()

    def write(self, text, name):
        """Write the table as <folder>/<name>.tex."""
        return self._register(self.hook.write(self.folder / f"{name}.tex", text))
