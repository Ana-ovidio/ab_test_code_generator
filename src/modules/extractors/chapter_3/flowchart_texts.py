"""Texts of the flowcharts of Chapter 3 (Figures 3.1 and 3.5), read from src/configs/chapter_3_flowcharts.toml."""
from dataclasses import dataclass
from pathlib import Path

from src.hooks.toml_hook import TomlHook
from src.utils.base_extractor import BaseExtractor
from src.utils.paths import CONFIGS_DIR


@dataclass(frozen=True)
class FlowchartTexts:
    figure_3_1: dict
    figure_3_5: dict
    raw: dict          # copy of the file read, for the run manifest
    source: str        # path of the file read, for the run manifest


class FlowchartTextsExtractor(BaseExtractor):
    DEFAULT_PATH = CONFIGS_DIR / "chapter_3_flowcharts.toml"
    KEYS_3_1 = ("steps", "note", "label_accepted", "label_not_accepted")
    KEYS_3_5 = ("inputs", "step_a", "step_b", "step_c", "step_d", "decision_error", "decision_power", "accepted",
                "repeat", "increase", "infeasible", "label_yes_error", "label_yes_power", "label_no_error",
                "label_recalibrate", "label_no_power", "label_repeat_check", "label_limit")

    def __init__(self, hook=None):
        super().__init__()
        self.hook = hook or TomlHook()

    def extract(self, path=None):
        path = Path(path) if path else self.DEFAULT_PATH
        data, source = self.hook.read(path), str(path)
        figure_3_1 = self.hook.section(data, "figure_3_1", source)
        figure_3_5 = self.hook.section(data, "figure_3_5", source)
        self.hook.require_keys(figure_3_1, self.KEYS_3_1, f"{source} [figure_3_1]")
        self.hook.require_keys(figure_3_5, self.KEYS_3_5, f"{source} [figure_3_5]")
        return FlowchartTexts(figure_3_1=figure_3_1, figure_3_5=figure_3_5, raw=data, source=source)
