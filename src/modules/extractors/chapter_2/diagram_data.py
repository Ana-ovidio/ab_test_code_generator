"""Texts and fixed data of the diagrams of Chapter 2 (Figures 2.1 and A.1), read from
src/configs/chapter_2_diagrams.toml."""
from dataclasses import dataclass
from pathlib import Path

from src.hooks.toml_hook import TomlHook
from src.utils.base_extractor import BaseExtractor
from src.utils.paths import CONFIGS_DIR


@dataclass(frozen=True)
class DiagramData:
    figure_2_1: dict
    figure_a_1: dict
    raw: dict          # copy of the file read, for the run manifest
    source: str        # path of the file read, for the run manifest


class DiagramDataExtractor(BaseExtractor):
    DEFAULT_PATH = CONFIGS_DIR / "chapter_2_diagrams.toml"
    KEYS_2_1 = ("sections", "comparison")
    KEYS_A_1 = ("title", "z_columns", "w", "label_w", "label_projection", "label_residual", "label_orthogonal",
                "label_plane", "label_sum", "axis_labels", "axis_directions", "axis_lengths", "plane_ranges",
                "identity_tolerance")
    DIMENSION = 3      # Figure A.1 is drawn in three dimensions

    def __init__(self, hook=None):
        super().__init__()
        self.hook = hook or TomlHook()

    def extract(self, path=None, **kwargs):
        hook = self.hook
        path = Path(path) if path else self.DEFAULT_PATH
        data, source = hook.read(path), str(path)
        figure_2_1 = hook.section(data, "figure_2_1", source)
        figure_a_1 = hook.section(data, "figure_a_1", source)
        hook.require_keys(figure_2_1, self.KEYS_2_1, f"{source} [figure_2_1]")
        hook.require_keys(figure_a_1, self.KEYS_A_1, f"{source} [figure_a_1]")
        n = self.DIMENSION
        hook.require(len(figure_a_1["w"]) == n and all(len(column) == n for column in figure_a_1["z_columns"]),
                     f"{source} [figure_a_1]: w and each column of z_columns must have {n} values")
        hook.require(len(figure_a_1["axis_labels"]) == len(figure_a_1["axis_directions"])
                     == len(figure_a_1["axis_lengths"]) == n,
                     f"{source} [figure_a_1]: axis_labels, axis_directions and axis_lengths must have {n} values")
        return DiagramData(figure_2_1=figure_2_1, figure_a_1=figure_a_1, raw=data, source=source)
