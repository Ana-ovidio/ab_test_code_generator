"""Saves Matplotlib figures."""
import matplotlib.pyplot as plt

from src.hooks.base_hook import BaseHook


class FigureHook(BaseHook):
    def write(self, path, figure):
        """Save the figure (format given by the file extension) and close it."""
        path = self._prepare(path)
        figure.savefig(path)
        plt.close(figure)
        return path
