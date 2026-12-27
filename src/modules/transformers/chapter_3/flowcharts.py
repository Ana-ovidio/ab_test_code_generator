"""Flowcharts of Chapter 3: Figure 3.1 (procedure) and Figure 3.5 (algorithm with simulated constraints).

There is no computation. The text fixes the wording of the boxes and labels and, in Figure 3.5, the meaning of
the colors (steps in lilac use the analytical expressions; in orange, the simulation). Layout, links between
boxes, shades and line breaks are choices of this code.
"""
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyBboxPatch, Polygon

from src.modules.transformers.chapter_3.figures import FigureTransformer
from src.utils.plot_style import PlotStyle

GRAY, ORANGE, PURPLE = PlotStyle.GRAY, PlotStyle.ORANGE, PlotStyle.PURPLE


class FlowchartCanvas:
    """Axis measured in inches with helpers to draw boxes, diamonds, arrows and labels."""

    WHITE_FRACTION = 0.80            # light fill: mix of the color with this fraction of white
    NEUTRAL_COLOR = "#F2F2F2"        # fill of the boxes without a step color
    FONT = PlotStyle.SMALL_FONT
    LABEL_FONT = PlotStyle.SMALL_FONT - 0.5

    def __init__(self, width, height):
        self.figure, self.axis = plt.subplots(figsize=(width, height))
        self.figure.subplots_adjust(left=0, right=1, bottom=0, top=1)
        self.axis.set_xlim(0, width)
        self.axis.set_ylim(0, height)
        self.axis.set_aspect("equal")
        self.axis.axis("off")

    @classmethod
    def light(cls, color):
        """Light shade of a color: mix with white at WHITE_FRACTION."""
        return tuple(cls.WHITE_FRACTION + (1 - cls.WHITE_FRACTION) * component for component in to_rgb(color))

    @staticmethod
    def wrap(text, width):
        """Break the text into lines of up to `width` characters, without splitting spans between dollar signs.

        The length of a formula is counted without the commands, approximately (half of the characters).
        """
        words, current, inside = [], "", False
        for character in text:
            if character == "$":
                inside = not inside
            if character == " " and not inside:
                words.append(current)
                current = ""
            else:
                current += character
        words.append(current)
        lines, line, size = [], [], 0
        for word in words:
            length = len(word) // 2 if "$" in word else len(word)
            if line and size + 1 + length > width:
                lines.append(" ".join(line))
                line, size = [], 0
            size += length + (1 if line else 0)
            line.append(word)
        lines.append(" ".join(line))
        return "\n".join(lines)

    def box(self, identifier, center, width, height, text, fill, edge, text_width, dashed=False, font=None):
        x, y = center
        patch = FancyBboxPatch((x - width / 2, y - height / 2), width, height,
                               boxstyle="round,pad=0,rounding_size=0.04", facecolor=fill, edgecolor=edge,
                               linewidth=0.8, linestyle="--" if dashed else "-")
        patch.set_gid(identifier)
        self.axis.add_patch(patch)
        self.axis.text(x, y, self.wrap(text, text_width), ha="center", va="center", fontsize=font or self.FONT,
                       gid="text_" + identifier, linespacing=1.15)

    def diamond(self, identifier, center, width, height, text):
        x, y = center
        patch = Polygon([(x - width / 2, y), (x, y + height / 2), (x + width / 2, y), (x, y - height / 2)],
                        closed=True, facecolor=self.NEUTRAL_COLOR, edgecolor=GRAY, linewidth=0.8)
        patch.set_gid(identifier)
        self.axis.add_patch(patch)
        self.axis.text(x, y, text, ha="center", va="center", fontsize=self.FONT, gid="text_" + identifier)

    def arrow(self, points):
        """Polyline through the points, with an arrow head at the last one."""
        for start, end in zip(points[:-2], points[1:-1]):
            self.axis.plot([start[0], end[0]], [start[1], end[1]], color=GRAY, lw=0.8, solid_capstyle="round")
        self.axis.annotate("", xy=points[-1], xytext=points[-2],
                           arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=0.8, shrinkA=0, shrinkB=0,
                                           mutation_scale=7))

    def label(self, identifier, position, text, align="center", vertical="center"):
        self.axis.text(position[0], position[1], text, ha=align, va=vertical, fontsize=self.LABEL_FONT, color=GRAY,
                       gid="label_" + identifier)


class ProcedureFlowchart(FigureTransformer):
    """Figure 3.1: sizing procedure in seven steps.

    Seven numbered boxes in a row, linked in order 1 to 7; "aceito" on the arrow from step 6 to 7; "não aceito:
    aumenta n ou T" on an arrow that leaves step 6 and comes back to it; interference note in a dashed box.
    """

    FONT = 6.2        # seven boxes in a row across the page width need a smaller font

    def draw(self, texts):
        data = texts.figure_3_1
        figure_width, figure_height = 6.5, 2.45
        canvas = FlowchartCanvas(figure_width, figure_height)
        n_steps = len(data["steps"])
        width, height, margin = 0.78, 1.20, 0.05
        accepted_gap = 0.44            # wider gap between the last two steps, where the label "aceito" goes
        gap = (figure_width - 2 * margin - n_steps * width - accepted_gap) / (n_steps - 2)
        y = 1.12
        centers = [margin + width / 2 + i * (width + gap) for i in range(n_steps - 1)]
        centers.append(centers[-1] + width + accepted_gap)
        for i, (x, text) in enumerate(zip(centers, data["steps"]), start=1):
            canvas.box(f"step_{i}", (x, y), width, height, f"{i}. {text}", canvas.NEUTRAL_COLOR, GRAY, text_width=14,
                       font=self.FONT)
        for left, right in zip(centers[:-1], centers[1:]):
            canvas.arrow([(left + width / 2, y), (right - width / 2, y)])
        second_last, last = centers[-2], centers[-1]
        canvas.label("accepted", ((second_last + last) / 2, y + 0.05), data["label_accepted"], vertical="bottom")
        top = y + height / 2
        canvas.arrow([(second_last + 0.22, top), (second_last + 0.22, top + 0.20), (second_last - 0.22, top + 0.20),
                      (second_last - 0.22, top)])
        canvas.label("not_accepted", (second_last, top + 0.25), data["label_not_accepted"], vertical="bottom")
        canvas.box("note", (figure_width / 2, 0.22), 4.6, 0.26, data["note"], "white", GRAY, text_width=200,
                   dashed=True)
        return canvas.figure


class AlgorithmFlowchart(FigureTransformer):
    """Figure 3.5: algorithm with constraints checked by simulation, for one duration T.

    Column: inputs, a), b), c), d), type I error decision, power decision, accepted design and repetition for
    each T. "não" of the type I error goes back to b) ("recalibra"); "não" of the power leads to "Aumenta n",
    from which "repete a verificação" goes back to d) and the limit leads to "Duração T inviável".
    Colors: a) and c) in lilac (analytical expressions), b) and d) in orange (simulation); the others, neutral.
    """

    def draw(self, texts):
        data = texts.figure_3_5
        canvas = FlowchartCanvas(6.2, 7.3)
        x, width = 2.55, 3.5
        lilac, orange, neutral = canvas.light(PURPLE), canvas.light(ORANGE), canvas.NEUTRAL_COLOR
        y = dict(inputs=6.95, a=6.20, b=5.40, c=4.60, d=3.80, error=2.95, power=2.05, accepted=1.20, repeat=0.45)
        height = 0.50
        canvas.box("inputs", (x, y["inputs"]), width, 0.40, data["inputs"], neutral, GRAY, 62)
        canvas.box("step_a", (x, y["a"]), width, height, data["step_a"], lilac, PURPLE, 62)
        canvas.box("step_b", (x, y["b"]), width, height, data["step_b"], orange, ORANGE, 62)
        canvas.box("step_c", (x, y["c"]), width, height, data["step_c"], lilac, PURPLE, 62)
        canvas.box("step_d", (x, y["d"]), width, height, data["step_d"], orange, ORANGE, 62)
        diamond_width, diamond_height = 1.9, 0.62
        canvas.diamond("decision_error", (x, y["error"]), diamond_width, diamond_height, data["decision_error"])
        canvas.diamond("decision_power", (x, y["power"]), diamond_width, diamond_height, data["decision_power"])
        canvas.box("accepted", (x, y["accepted"]), width, 0.40, data["accepted"], neutral, GRAY, 62)
        canvas.box("repeat", (x, y["repeat"]), width, 0.50, data["repeat"], neutral, GRAY, 62)
        x_right, width_right = 5.25, 1.55
        canvas.box("increase", (x_right, y["power"]), width_right, 0.50, data["increase"], neutral, GRAY, 24)
        canvas.box("infeasible", (x_right, y["accepted"]), width_right, 0.40, data["infeasible"], neutral, GRAY, 24)
        # main column
        canvas.arrow([(x, y["inputs"] - 0.20), (x, y["a"] + height / 2)])
        canvas.arrow([(x, y["a"] - height / 2), (x, y["b"] + height / 2)])
        canvas.arrow([(x, y["b"] - height / 2), (x, y["c"] + height / 2)])
        canvas.arrow([(x, y["c"] - height / 2), (x, y["d"] + height / 2)])
        canvas.arrow([(x, y["d"] - height / 2), (x, y["error"] + diamond_height / 2)])
        canvas.arrow([(x, y["error"] - diamond_height / 2), (x, y["power"] + diamond_height / 2)])
        canvas.label("yes_error", (x + 0.08, (y["error"] + y["power"]) / 2), data["label_yes_error"], align="left")
        canvas.arrow([(x, y["power"] - diamond_height / 2), (x, y["accepted"] + 0.20)])
        canvas.label("yes_power", (x + 0.08, (y["power"] - diamond_height / 2 + y["accepted"] + 0.20) / 2),
                     data["label_yes_power"], align="left")
        canvas.arrow([(x, y["accepted"] - 0.20), (x, y["repeat"] + 0.25)])
        # type I error violated: recalibrate, back to b)
        x_left = 0.38
        canvas.arrow([(x - diamond_width / 2, y["error"]), (x_left, y["error"]), (x_left, y["b"]),
                      (x - width / 2, y["b"])])
        canvas.label("no_error", (x - diamond_width / 2 - 0.06, y["error"] + 0.06), data["label_no_error"],
                     align="right", vertical="bottom")
        canvas.axis.text(x_left - 0.07, (y["error"] + y["b"]) / 2, data["label_recalibrate"], ha="right", va="center",
                         rotation=90, fontsize=canvas.LABEL_FONT, color=GRAY, gid="label_recalibrate")
        # power violated: increase n, repeat the check or declare the duration infeasible
        canvas.arrow([(x + diamond_width / 2, y["power"]), (x_right - width_right / 2, y["power"])])
        canvas.label("no_power", (x + diamond_width / 2 + 0.06, y["power"] + 0.06), data["label_no_power"],
                     align="left", vertical="bottom")
        canvas.arrow([(x_right, y["power"] + 0.25), (x_right, y["d"]), (x + width / 2, y["d"])])
        canvas.label("repeat_check", (x_right + 0.07, (y["power"] + 0.25 + y["d"]) / 2),
                     canvas.wrap(data["label_repeat_check"], 10), align="left")
        canvas.arrow([(x_right, y["power"] - 0.25), (x_right, y["accepted"] + 0.20)])
        canvas.label("limit", (x_right + 0.07, (y["power"] - 0.25 + y["accepted"] + 0.20) / 2),
                     canvas.wrap(data["label_limit"], 12), align="left")
        return canvas.figure
