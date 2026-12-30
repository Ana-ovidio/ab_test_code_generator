"""Record of one pipeline run: environment, parameters, seeds, duration and checksums of the outputs."""
import hashlib
import platform
import sys
import time
from pathlib import Path
from datetime import datetime, timezone

import matplotlib
import numpy
import scipy

from src.utils.paths import PROJECT_ROOT


class RunManifest:
    """Collects what is needed to reproduce a run and returns it as a dictionary."""

    def __init__(self, pipeline, profile, configuration, configuration_file):
        self.pipeline, self.profile = pipeline, profile
        self.configuration, self.configuration_file = configuration, self.portable(configuration_file)
        self.started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        self._start = time.time()
        self.seeds, self.replicas, self.notes = {}, {}, []

    @staticmethod
    def portable(path):
        """Path as recorded: relative to the project root when inside it, else only the file name, so the
        manifest does not carry the folders of whoever ran it."""
        path = Path(str(path)).resolve()
        return path.relative_to(PROJECT_ROOT).as_posix() if path.is_relative_to(PROJECT_ROOT) else path.name

    def record_seeds(self, **seeds):
        self.seeds.update(seeds)

    def record_replicas(self, **replicas):
        self.replicas.update(replicas)

    def note(self, text):
        self.notes.append(text)

    @staticmethod
    def checksum(path):
        """SHA-256 of a file, in hexadecimal."""
        digest = hashlib.sha256()
        with open(path, "rb") as file:
            for block in iter(lambda: file.read(1 << 20), b""):
                digest.update(block)
        return digest.hexdigest()

    def as_record(self, written):
        return dict(
            pipeline=self.pipeline, profile=self.profile, started_at=self.started_at,
            seconds=round(time.time() - self._start, 3),
            environment=dict(python=sys.version.split()[0], numpy=numpy.__version__, scipy=scipy.__version__,
                             matplotlib=matplotlib.__version__, platform=platform.platform(),
                             machine=platform.machine()),
            seeds=self.seeds, replicas=self.replicas, notes=self.notes,
            configuration_file=self.configuration_file, configuration=self.configuration,
            files=[dict(file=path.name, sha256=self.checksum(path)) for path in written])
