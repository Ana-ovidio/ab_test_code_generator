"""Reads and writes CSV tables without pandas: columns as NumPy vectors.

The saved results of Chapter 2 were written by pandas: numbers in the shortest representation that recovers
the value and an empty cell where the measure was not computed. This hook reads and writes the same format.
"""
import csv
import math
from pathlib import Path

import numpy as np

from src.hooks.base_hook import BaseHook


class CsvHook(BaseHook):
    def read(self, path, text_columns=("cenario",)):
        """Read a CSV with a header and return {column: vector}; an empty cell becomes NaN.

        text_columns: columns kept as text; the others are converted to float.
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"results file not found: {path}. Run the simulation first, with the same "
                                    "profile and output folder, or read the saved results.")
        with open(path, encoding="utf-8", newline="") as file:
            reader = csv.reader(file)
            header = next(reader)
            rows = [row for row in reader if row]
        table = {}
        for position, name in enumerate(header):
            values = [row[position] for row in rows]
            if name in text_columns:
                table[name] = np.array(values, dtype=str)
            else:
                table[name] = np.array([float(value) if value != "" else math.nan for value in values], dtype=float)
        return table

    @staticmethod
    def _cell(value):
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return ""
        if isinstance(value, float):
            return repr(value)
        return str(value)

    @classmethod
    def text(cls, rows, columns):
        """CSV text: one line per dictionary, in the given columns; a missing key or NaN becomes an empty cell."""
        parts = [",".join(columns)]
        for row in rows:
            parts.append(",".join(cls._cell(row.get(column)) for column in columns))
        return "\n".join(parts) + "\n"

    @staticmethod
    def select(table, mask):
        """Rows of the table where the mask is true."""
        return {name: values[mask] for name, values in table.items()}
