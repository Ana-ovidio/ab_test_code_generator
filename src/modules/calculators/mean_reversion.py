"""Mean reversion of the deviation of the treatment effect (Section 2.4.2)."""
import math


class MeanReversion:
    @staticmethod
    def half_life(persistence):
        """Half-life of the deviation of the effect, in periods. Equation (2.40): h = ln(1/2) / ln(phi)."""
        return math.log(0.5) / math.log(persistence)
