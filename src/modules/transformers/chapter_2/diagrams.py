"""Diagrams of Chapter 2: Figure 2.1 (organization of the chapter) and Figure A.1 (projection on col(Z)).

Neither has a computation in the text. Figure 2.1 only carries the wording of the boxes. Figure A.1 is drawn
from a fixed matrix Z and a fixed vector W (a choice, in the configuration): the projection and the orthogonal
component shown are computed from them. Layout, colours and line breaks are choices of this code.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (the backend is chosen before importing pyplot)
import numpy as np  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

from src.modules.calculators.orthogonal_projection import OrthogonalProjection  # noqa: E402
from src.modules.transformers.chapter_3.flowcharts import FlowchartCanvas  # noqa: E402
from src.utils.base_transformer import BaseTransformer  # noqa: E402
from src.utils.plot_style import PlotStyle  # noqa: E402


class ChapterOrganizationFlowchart(BaseTransformer):
    """Figure 2.1: one box per section in a row, linked in order, and the simulation section below them,
    reached from the first and from the last box."""

    WIDTH, HEIGHT = 6.3, 1.95                    # figure, in inches
    BOX_WIDTH, BOX_HEIGHT, GAP = 1.36, 0.82, 0.22
    BOTTOM_WIDTH, BOTTOM_HEIGHT = 2.85, 0.46
    ROW_Y, BOTTOM_Y = 1.45, 0.33
    FONT = 8

    def process_data(self, texts, **kwargs):
        PlotStyle.apply()
        data = texts.figure_2_1
        canvas = FlowchartCanvas(self.WIDTH, self.HEIGHT)
        sections = data["sections"]
        row_width = len(sections) * self.BOX_WIDTH + (len(sections) - 1) * self.GAP
        left = (self.WIDTH - row_width) / 2
        centers = [left + self.BOX_WIDTH / 2 + i * (self.BOX_WIDTH + self.GAP) for i in range(len(sections))]
        for i, (x, text) in enumerate(zip(centers, sections), start=1):
            canvas.box(f"section_{i}", (x, self.ROW_Y), self.BOX_WIDTH, self.BOX_HEIGHT, text, "white",
                       PlotStyle.GRAY, text_width=200, font=self.FONT)
        for start, end in zip(centers[:-1], centers[1:]):
            canvas.arrow([(start + self.BOX_WIDTH / 2, self.ROW_Y), (end - self.BOX_WIDTH / 2, self.ROW_Y)])
        middle = self.WIDTH / 2
        canvas.box("comparison", (middle, self.BOTTOM_Y), self.BOTTOM_WIDTH, self.BOTTOM_HEIGHT, data["comparison"],
                   "white", PlotStyle.GRAY, text_width=200, font=self.FONT)
        bottom_of_row = self.ROW_Y - self.BOX_HEIGHT / 2
        canvas.arrow([(centers[0], bottom_of_row), (centers[0], self.BOTTOM_Y),
                      (middle - self.BOTTOM_WIDTH / 2, self.BOTTOM_Y)])
        canvas.arrow([(centers[-1], bottom_of_row), (centers[-1], self.BOTTOM_Y),
                      (middle + self.BOTTOM_WIDTH / 2, self.BOTTOM_Y)])
        return canvas.figure


class _SerifFigure(Figure):
    """Figure saved with the serif style it was drawn with (the loader calls savefig(path) later)."""

    def savefig(self, fname, **kwargs):
        with plt.rc_context(ProjectionDiagram.STYLE):
            return super().savefig(fname, **{"bbox_inches": "tight", **kwargs})


class ProjectionDiagram(BaseTransformer):
    """Figure A.1: a vector W, its projection P_Z W on the plane col(Z) and the orthogonal component M_Z W."""

    STYLE = {"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 10, "pdf.fonttype": 42}
    BLACK, BLUE, RED, NAVY = "#111111", "#1F3FA8", "#D62728", "#14205A"
    PLANE_FILL, PLANE_EDGE = "#E9EEF8", "#9FB1D6"
    RIGHT_ANGLE_SIZE = 0.09          # side of the right-angle mark, in drawing units

    def process_data(self, texts, **kwargs):
        """Return (figure, decomposition): the drawing and the computed projection it shows."""
        data = texts.figure_a_1
        decomposition = OrthogonalProjection(np.array(data["z_columns"]).T).decompose(data["w"])
        with plt.rc_context(self.STYLE):
            figure = self._draw(data, decomposition)
        return figure, decomposition

    def _draw(self, data, decomposition):
        directions = np.array(data["axis_directions"], dtype=float)       # row i: image of the unit vector e_i

        def on_page(point):
            return np.asarray(point, dtype=float) @ directions

        figure = plt.figure(FigureClass=_SerifFigure, figsize=(5.6, 4.2))
        axis = figure.add_axes([0, 0, 1, 1])
        axis.set_aspect("equal")
        axis.axis("off")
        (a_low, a_high), (b_low, b_high) = data["plane_ranges"]
        corners = [on_page((a, b, 0)) for a, b in ((a_low, b_low), (a_low, b_high), (a_high, b_high), (a_high, b_low))]
        axis.add_patch(Polygon(corners, closed=True, facecolor=self.PLANE_FILL, edgecolor=self.PLANE_EDGE,
                               linewidth=0.7, zorder=1))
        origin = np.zeros(2)

        def arrow(start, end, color, width, style="-", order=3):
            axis.annotate("", xy=end, xytext=start, zorder=order,
                          arrowprops=dict(arrowstyle="-|>", color=color, lw=width, linestyle=style, shrinkA=0,
                                          shrinkB=0, mutation_scale=10))

        label_offsets = ((0.02, -0.07), (0.07, -0.06), (-0.07, 0.07))
        for unit, length, label, offset in zip(np.eye(3), data["axis_lengths"], data["axis_labels"], label_offsets):
            tip = on_page(unit * length)
            arrow(origin, tip, self.BLACK, 0.8, order=2)
            axis.text(*(tip + offset), label, fontsize=12, ha="center", va="center")
        axis.text(0.0, -0.08, "0", fontsize=11, ha="center", va="center")

        tip, foot = on_page(decomposition.vector), on_page(decomposition.projection)
        arrow(origin, tip, self.BLACK, 1.5, order=5)
        arrow(origin, foot, self.BLUE, 1.5, order=5)
        arrow(foot, tip, self.RED, 1.2, style="--", order=4)
        axis.plot(*tip, "o", color=self.BLACK, ms=4, zorder=6)
        axis.plot(*foot, "o", color=self.BLUE, ms=4, zorder=6)
        # right-angle mark at the foot, between the orthogonal component and the projection
        along = -foot / np.linalg.norm(foot) * self.RIGHT_ANGLE_SIZE
        up = (tip - foot) / np.linalg.norm(tip - foot) * self.RIGHT_ANGLE_SIZE
        axis.plot(*np.array([foot + along, foot + along + up, foot + up]).T, color=self.BLACK, lw=0.8, zorder=6)

        axis.text(*(tip + (0.07, 0.07)), data["label_w"], fontsize=12, ha="center", va="center")
        note = dict(arrowstyle="->", lw=0.7, shrinkA=2, shrinkB=2)
        axis.annotate(data["label_residual"], xy=(foot + tip) / 2 + (0.02, 0.1), xytext=tip + (0.2, -0.22),
                      color=self.RED, fontsize=11, va="center", arrowprops=dict(note, color=self.RED))
        axis.text(*(tip + (0.47, -0.47)), data["label_orthogonal"], fontsize=11, ha="center", va="center",
                  bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor=self.RED, linewidth=0.8))
        axis.annotate(data["label_projection"], xy=foot * 0.65, xytext=(foot[0] * 0.78, -0.16), color=self.BLUE,
                      fontsize=11, ha="center", va="center", arrowprops=dict(note, color=self.BLUE))
        axis.text(*on_page((a_low * 0.42, b_high * 0.86, 0)), data["label_plane"], color=self.BLUE, fontsize=11,
                  ha="center", va="center")
        lowest = min(corner[1] for corner in corners)
        axis.text(0.78, lowest - 0.16, data["label_sum"], fontsize=11, ha="center", va="center",
                  bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor=self.BLACK, linewidth=0.8))
        highest = on_page((0, 0, data["axis_lengths"][2]))[1]
        axis.text(0.78, highest + 0.27, data["title"], fontsize=15, fontweight="bold", color=self.NAVY, ha="center",
                  va="center")
        xs = [corner[0] for corner in corners] + [on_page((0, data["axis_lengths"][1], 0))[0] + 0.12]
        axis.set_xlim(min(xs) - 0.1, max(xs) + 0.1)
        axis.set_ylim(lowest - 0.32, highest + 0.42)
        return figure
