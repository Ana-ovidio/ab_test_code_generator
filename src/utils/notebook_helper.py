"""Runtime helpers of the notebooks: parameters and a summary of what was written."""
import os

from src.utils.paths import PROJECT_ROOT


class NotebookHelper:
    """A notebook parameter is read from the environment variable ABTEST_<NAME>, else the default is used.

    This keeps the notebooks free of edits when they are run by a scheduler or by the tests, for example
    `ABTEST_PROFILE=full jupyter nbconvert --execute ...`.
    """

    PREFIX = "ABTEST_"

    @classmethod
    def get_parameter(cls, name, default):
        return os.environ.get(cls.PREFIX + name.upper(), default)

    @classmethod
    def get_profile(cls, default="quick"):
        return cls.get_parameter("profile", default)

    @classmethod
    def get_processes(cls):
        """Number of worker processes: ABTEST_PROCESSES, else every core of the machine."""
        return int(cls.get_parameter("processes", os.cpu_count() or 1))

    @classmethod
    def get_output_root(cls):
        """Folder that receives results/, figs/ and tables/: ABTEST_OUTPUT_ROOT, else None (the src folder)."""
        return cls.get_parameter("output_root", None)

    @staticmethod
    def show_outputs(paths):
        """Print the files written by the load step, relative to the project root."""
        for path in paths:
            try:
                print(path.relative_to(PROJECT_ROOT))
            except ValueError:
                print(path)
