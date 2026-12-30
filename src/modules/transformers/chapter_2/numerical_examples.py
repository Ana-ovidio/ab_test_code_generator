"""Motivating example and numerical examples of Sections 2.1.5 and 2.2.3.

Each transformer returns the values without rounding; printed_text gives the lines that the original program
printed (in Portuguese, the language of the dissertation), one block per example.
"""
import numpy as np

from src.utils.base_transformer import BaseTransformer

# Positions in the weekly pattern (Monday to Sunday) used in the sentence "2.9 units larger on Saturdays than
# on Tuesdays" (ctx:1130).
TUESDAY_INDEX, SATURDAY_INDEX = 1, 5


def to_json(values):
    """Convert the NumPy vectors to lists, to write JSON."""
    return {key: value.tolist() if isinstance(value, np.ndarray) else float(value)
            if isinstance(value, np.floating) else value for key, value in values.items()}


class MotivatingExampleTransformer(BaseTransformer):
    """Numbers of the motivating example (ctx:1124-1137)."""

    def process_data(self, cfg):
        """Standard deviation of the difference in means of one day, equation (2.10) with n0 = n1; difference
        between Saturday and Tuesday; accumulated trend between the first and the last day; and mean of
        E[tau_t] of equation (2.39) in the first week and in the whole test. cfg: MotivatingExample.
        """
        week = np.array(cfg.weekly_pattern)
        effect = cfg.long_run_effect + cfg.initial_excess * cfg.persistence ** np.arange(cfg.n_days)
        return dict(
            daily_difference_sd=cfg.error_sd * np.sqrt(1 / cfg.units_per_group + 1 / cfg.units_per_group),
            saturday_minus_tuesday=week[SATURDAY_INDEX] - week[TUESDAY_INDEX],
            accumulated_trend=cfg.daily_slope * (cfg.n_days - 1),
            mean_effect_first_week=effect[:cfg.first_week_days].mean(),
            mean_effect_total=effect.mean())

    @staticmethod
    def printed_text(example):
        lines = ["== Exemplo motivador ==",
                 f"desvio-padrão da diferença diária: {example['daily_difference_sd']:.2f}",
                 f"sábado menos terça-feira: {example['saturday_minus_tuesday']:.1f};  "
                 f"tendência em 30 dias: {example['accumulated_trend']:.2f}",
                 f"efeito médio: {example['mean_effect_first_week']:.2f} na primeira semana, "
                 f"{example['mean_effect_total']:.2f} em 30 dias"]
        return "\n".join(lines) + "\n"


class DifferenceInMeansExampleTransformer(BaseTransformer):
    """Example of Section 2.1.5 (ctx:1330-1391): eight units, difference in means and its variance."""

    def process_data(self, cfg):
        """Effect by equation (2.5); theoretical variance by equation (2.10) with sigma^2 of the generating
        mechanism; sigma^2 estimated by SSR/(n - 2) (ctx:1369-1373) and estimated variance by the same
        equation (2.10). cfg: LinearExamples.
        """
        errors = np.array(cfg.errors)
        assignment = np.array(cfg.assignment_2_1_5)
        y = cfg.intercept + cfg.effect * assignment + errors
        y_control, y_treatment = y[assignment == 0], y[assignment == 1]
        n_control, n_treatment = len(y_control), len(y_treatment)
        residual_sum_of_squares = (((y_control - y_control.mean()) ** 2).sum()
                                   + ((y_treatment - y_treatment.mean()) ** 2).sum())
        residual_variance = residual_sum_of_squares / (len(y) - 2)
        sum_of_inverses = 1 / n_control + 1 / n_treatment
        estimated_variance = residual_variance * sum_of_inverses
        return dict(
            assignment=assignment, errors=errors, y=y, control_mean=y_control.mean(),
            treatment_mean=y_treatment.mean(), effect=y_treatment.mean() - y_control.mean(),
            theoretical_variance=cfg.error_variance * sum_of_inverses,
            theoretical_standard_error=np.sqrt(cfg.error_variance * sum_of_inverses),
            residual_sum_of_squares=residual_sum_of_squares, residual_variance=residual_variance,
            estimated_variance=estimated_variance, estimated_standard_error=np.sqrt(estimated_variance))

    @staticmethod
    def printed_text(example):
        lines = ["== Seção 2.1.5: modelo linear simples ==", "unidade  W   erro     y"]
        for i in range(len(example["y"])):
            lines.append(f"{i+1:7d}  {example['assignment'][i]}  {example['errors'][i]:+.2f}  {example['y'][i]:.2f}")
        lines += [f"médias {example['control_mean']:.2f} e {example['treatment_mean']:.2f};  "
                  f"efeito estimado {example['effect']:.2f}",
                  f"variância teórica {example['theoretical_variance']:.2f};  "
                  f"SQR {example['residual_sum_of_squares']:.2f};  "
                  f"s2 {example['residual_variance']:.2f};  variância estimada {example['estimated_variance']:.2f};  "
                  f"erro-padrão {example['estimated_standard_error']:.2f}"]
        return "\n".join(lines) + "\n"


class FrischWaughLovellExampleTransformer(BaseTransformer):
    """Example of Section 2.2.3 (ctx:1486-1522): trend and sine-cosine pair, by Frisch-Waugh-Lovell."""

    def process_data(self, cfg):
        """Z = [1, t, sin, cos] (equation (2.12)); M_Z = I - Z(Z'Z)^{-1}Z' (equation (2.13)); effect by
        equation (2.14); R^2 of W on Z by equation (2.16), 1 - W'M_Z W / (n1 n0 / n); theoretical variance by
        equation (2.15); sigma^2 estimated with n - 5 degrees of freedom (ctx:1521). The vector y is rounded
        before the projection, as in the table of ctx:1494-1501. cfg: LinearExamples.
        """
        errors = np.array(cfg.errors)
        assignment = np.array(cfg.assignment_2_2_3, dtype=float)
        n_units = len(errors)
        time = np.arange(1, n_units + 1.0)
        sine = np.sin(2 * np.pi * time / cfg.cycle_period)
        cosine = np.cos(2 * np.pi * time / cfg.cycle_period)
        y = np.round(cfg.intercept + cfg.effect * assignment + cfg.trend_coefficient * time
                     + cfg.sine_coefficient * sine + cfg.cosine_coefficient * cosine + errors,
                     cfg.rounding_places)
        calendar = np.column_stack([np.ones(n_units), time, sine, cosine])
        residual_maker = np.eye(n_units) - calendar @ np.linalg.solve(calendar.T @ calendar, calendar.T)
        assignment_residual, y_residual = residual_maker @ assignment, residual_maker @ y
        numerator, denominator = assignment_residual @ y_residual, assignment_residual @ assignment_residual
        effect = numerator / denominator
        degrees_of_freedom = n_units - (calendar.shape[1] + 1)
        residual_variance = ((y_residual - effect * assignment_residual) ** 2).sum() / degrees_of_freedom
        n_treatment = assignment.sum()
        n_control = n_units - n_treatment
        return dict(
            assignment=assignment, time=time, errors=errors, y=y, assignment_residual=assignment_residual,
            y_residual=y_residual, numerator=numerator, denominator=denominator, effect=effect,
            assignment_r2=1 - denominator / (n_treatment * n_control / n_units),
            theoretical_variance=cfg.error_variance / denominator,
            theoretical_standard_error=np.sqrt(cfg.error_variance / denominator),
            degrees_of_freedom=degrees_of_freedom, residual_variance=residual_variance,
            estimated_variance=residual_variance / denominator)

    @staticmethod
    def printed_text(example):
        lines = ["== Seção 2.2.3: tendência e sazonalidade determinísticas ==", "i  W  t  S   erro     y"]
        for i in range(len(example["y"])):
            lines.append(f"{i+1}  {example['assignment'][i]:.0f}  {example['time'][i]:.0f}  "
                         f"{example['time'][i]:.0f}  {example['errors'][i]:+.2f}  {example['y'][i]:.2f}")
        lines += [f"W residual: {np.round(example['assignment_residual'], 3)}",
                  f"Y residual: {np.round(example['y_residual'], 3)}",
                  f"efeito = {example['numerator']:.4f} / {example['denominator']:.4f} = {example['effect']:.3f};  "
                  f"R2 de W: {example['assignment_r2']:.4f}",
                  f"variância teórica {example['theoretical_variance']:.3f};  "
                  f"erro-padrão {example['theoretical_standard_error']:.3f};  "
                  f"s2 {example['residual_variance']:.2f};  variância estimada {example['estimated_variance']:.2f}"]
        return "\n".join(lines) + "\n"
