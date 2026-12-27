"""Container of what a pipeline produces before it is written."""
from dataclasses import dataclass, field


@dataclass
class ETLOutput:
    """Results of a transform step, by destination.

    json: file stem -> data written as JSON in the results folder.
    text: file name -> text written as is in the results folder (for example, a CSV).
    tables: file stem -> LaTeX text written in the tables folder.
    figures: file stem -> Matplotlib figure written as PDF in the figs folder.
    """

    json: dict = field(default_factory=dict)
    text: dict = field(default_factory=dict)
    tables: dict = field(default_factory=dict)
    figures: dict = field(default_factory=dict)
