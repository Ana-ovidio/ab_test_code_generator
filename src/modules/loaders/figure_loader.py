"""Writes figures as PDF in the figs folder."""
from pathlib import Path

from src.hooks.figure_hook import FigureHook
from src.utils.base_loader import BaseLoader


class FigureLoader(BaseLoader):
    def __init__(self, folder):
        super().__init__()
        self.folder = Path(folder)
        self.hook = FigureHook()

    def write(self, figure, name):
        """Write the figure as <folder>/<name>.pdf and close it."""
        return self._register(self.hook.write(self.folder / f"{name}.pdf", figure))
