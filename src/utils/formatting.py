"""Number formats of the dissertation text (Portuguese): thousands dot and decimal comma."""


class NumberFormat:
    @staticmethod
    def thousands(value):
        """Integer with a dot as thousands separator: 7.064."""
        return f"{value:,.0f}".replace(",", ".")

    @staticmethod
    def decimal_comma(value, places=3):
        """Number with a decimal comma for LaTeX: 0{,}055."""
        return f"{value:.{places}f}".replace(".", "{,}")
