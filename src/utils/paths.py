"""Where the project lives and where each profile writes its outputs."""
from dataclasses import dataclass
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_DIR.parent
CONFIGS_DIR = SRC_DIR / "configs"
PROFILES = ("quick", "full")


@dataclass(frozen=True)
class OutputPaths:
    """Folders of results, figures and tables of one chapter.

    The full profile writes to src/results/<chapter>, src/figs/<chapter> and src/tables/<chapter>; the quick
    profile writes to the same folders with a `quick` level, so test runs never overwrite the real outputs.
    """

    results: Path
    figures: Path
    tables: Path

    @classmethod
    def for_profile(cls, profile, chapter, root=None):
        root = Path(root) if root else SRC_DIR
        level = Path(chapter) if profile == "full" else Path("quick") / chapter
        return cls(results=root / "results" / level, figures=root / "figs" / level, tables=root / "tables" / level)
