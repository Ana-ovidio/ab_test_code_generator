"""Console logger shared by every class of the project."""
import logging


def get_logger(name, level=logging.INFO):
    """Return a logger that writes `time level name: message` to the console, configured once."""
    logger = logging.getLogger(name)
    root = logging.getLogger("src")
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s", "%H:%M:%S"))
        root.addHandler(handler)
        root.setLevel(level)
        root.propagate = False
    return logger if name.startswith("src") else logging.getLogger(f"src.{name}")
