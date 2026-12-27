"""Reads and writes JSON files."""
import json
from pathlib import Path

from src.hooks.base_hook import BaseHook


class JsonHook(BaseHook):
    def read(self, path):
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"results file not found: {path}. Run the notebook that writes it first, "
                                    "with the same profile.")
        with open(path, encoding="utf-8") as file:
            return json.load(file)

    def write(self, path, data, indent=1):
        """Write JSON keeping accented characters (ensure_ascii=False)."""
        path = self._prepare(path)
        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=indent)
        return path

    @staticmethod
    def normalize(data):
        """Same structure after a JSON round trip (lists in place of tuples), to compare with a file."""
        return json.loads(json.dumps(data))
