"""LaTeX body of Tables 2.2 and 2.3 (numerical example of the Kalman filter)."""
import numpy as np

from src.utils.base_transformer import BaseTransformer


def signed(value, places):
    """Decimal comma and typographic minus sign of LaTeX (math mode)."""
    text = f"{abs(value):.{places}f}".replace(".", "{,}")
    return f"${'-' if value < 0 else ''}{text}$"


class FilterExampleDataTable(BaseTransformer):
    """Table 2.2 (ctx:1817-1824): period, level, means of control and treatment and contrast."""

    def process_data(self, level, means):
        lines = []
        for t in range(len(level)):
            values = (level[t], means[t, 0], means[t, 1], means[t, 1] - means[t, 0])
            lines.append(f"{t + 1} & " + " & ".join(signed(value, 2) for value in values) + " \\\\")
        return "\n".join(lines) + "\n"


class FilterExampleFilterTable(BaseTransformer):
    """Table 2.3 (ctx:1853-1862): innovations, gain rows, filtered states and variances.

    Decimal places as in the text: innovations, gain and filtered level with three, effect and variances with
    four. In period 1 the diffuse initialization gives no prediction: the innovation gets a dash and the
    predicted variance, infinity.
    """

    def process_data(self, trajectory):
        lines = []
        for t in range(len(trajectory.innovation)):
            gain, innovation = trajectory.gain[t], trajectory.innovation[t]
            state, filtered_cov = trajectory.filtered_state[t], trajectory.filtered_cov[t]
            predicted_variance = trajectory.predicted_cov[t][0, 0]
            if np.isinf(predicted_variance):
                innovations, predicted = "--- & ---", "$\\infty$"
            else:
                innovations = f"{signed(innovation[0], 3)} & {signed(innovation[1], 3)}"
                predicted = signed(predicted_variance, 4)
            lines.append(
                f"{t + 1} & {innovations} & ({signed(gain[0, 0], 3)}; {signed(gain[0, 1], 3)}) & "
                f"({signed(gain[1, 0], 3)}; {signed(gain[1, 1], 3)}) & {signed(state[0], 3)} & "
                f"{signed(state[1], 4)} & {predicted} / {signed(filtered_cov[0, 0], 4)} & "
                f"{signed(filtered_cov[1, 1], 4)} \\\\")
        return "\n".join(lines) + "\n"
