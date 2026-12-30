"""Kalman filter with two observations per period (means of the control and of the treatment groups).

There are two cores that do the same computation:

- "c": native/kf.c, compiled on the first call with the compiler and the options of the [filter] section of
  src/configs/chapter_2.toml. It is what the text states was used.
- "numpy": TwoSeriesKalmanFilter.numpy_core, with the same operations in the same order, without a compiler.

The filter of Chapter 3 (src/modules/calculators/kalman_filter.py) is not reused because its computation
differs from that of kf.c (symmetrization, likelihood constant and value returned on an invalid determinant).
"""
import ctypes
import hashlib
import math
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.hooks.toml_hook import ConfigurationError
from src.modules.extractors.chapter_2.study_parameters import MAXIMUM_STATE_DIMENSION
from src.utils.logger import get_logger
from src.utils.paths import SRC_DIR
from src.utils.run_manifest import RunManifest

_logger = get_logger(__name__)

C_SOURCE = Path(__file__).with_name("native") / "kf.c"
BUILD_FOLDER_VARIABLE = "ABTEST_BUILD_DIR"
# Default folder of the compiled library: inside src/results, next to the other generated files.
DEFAULT_BUILD_FOLDER = SRC_DIR / "results" / ".compiled"
UNKNOWN_VERSION = "the compiler version could not be queried"
SECONDS_TO_QUERY_THE_VERSION = 20                 # limit of the call "<compiler> --version"; not in any computation
_loaded_libraries = {}                            # one loaded library per process and per configuration
_queried_versions = {}                            # one version query per process and per compiler


@dataclass(frozen=True)
class CompiledCore:
    """Identification of the C filter library used by a run (goes to the manifest)."""

    compiler_version: str          # first line of "<compiler> --version"
    command: str                   # compile command, with the paths reduced to the file name
    file: str                      # name of the loaded library file
    sha256: str                    # checksum of the loaded library


class KalmanCoreBuilder:
    """Compiles kf.c, loads it and identifies what was compiled."""

    @staticmethod
    def build_folder():
        """Folder of the compiled library: the environment variable or src/results/.compiled."""
        folder = os.environ.get(BUILD_FOLDER_VARIABLE)
        return Path(folder) if folder else DEFAULT_BUILD_FOLDER

    @staticmethod
    def compiler_version(compiler):
        """First line of "<compiler> --version"; UNKNOWN_VERSION if the query fails.

        The command name does not identify the compiler (on macOS, "gcc" is Apple Clang), and the maximum
        likelihood estimates change with the compiler.
        """
        if compiler not in _queried_versions:
            try:
                process = subprocess.run([compiler, "--version"], capture_output=True, text=True,
                                         timeout=SECONDS_TO_QUERY_THE_VERSION)
                lines = process.stdout.strip().splitlines() if process.returncode == 0 else []
            except (OSError, subprocess.SubprocessError):
                lines = []
            _queried_versions[compiler] = lines[0].strip() if lines else UNKNOWN_VERSION
        return _queried_versions[compiler]

    @classmethod
    def library_file(cls, compiler, options, libraries):
        """Path of the library compiled for this source, this command and this compiler version.

        The name carries the digest of the three; changing the source, the options or the compiler (including
        the version, under the same command name) builds another library instead of reusing the old one.
        """
        key = (compiler, tuple(options), tuple(libraries), cls.compiler_version(compiler))
        digest = hashlib.sha256(C_SOURCE.read_bytes() + repr(key).encode()).hexdigest()[:16]
        return cls.build_folder() / f"kf_{digest}.so"

    @staticmethod
    def compile_command(compiler, options, libraries, source, target):
        """Command of the original program: gcc -O3 -march=native -shared -fPIC kf.c -o kf.so -lm."""
        return [compiler, *options, str(source), "-o", str(target), *libraries]

    @classmethod
    def load(cls, compiler, options, libraries):
        """Compile kf.c (if not yet compiled with this command and this compiler) and return the kf function.

        The compilation writes to a temporary file and renames it at the end, so parallel processes never read
        a half-written file.
        """
        key = (compiler, tuple(options), tuple(libraries))
        if key in _loaded_libraries:
            return _loaded_libraries[key]
        target = cls.library_file(compiler, options, libraries)
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            temporary = target.with_name(f"{target.stem}.{os.getpid()}.so")
            command = cls.compile_command(compiler, options, libraries, C_SOURCE, temporary)
            try:
                subprocess.run(command, check=True, capture_output=True, text=True)
            except (OSError, subprocess.CalledProcessError) as error:
                detail = getattr(error, "stderr", "") or str(error)
                raise ConfigurationError(
                    f"could not compile the C filter with {' '.join(command)}: {detail.strip()}. Install a C "
                    "compiler (on macOS, xcode-select --install) or use [filter] core = \"numpy\" in "
                    "src/configs/chapter_2.toml.") from error
            os.replace(temporary, target)
            _logger.info("C filter compiled as %s (%s)", target.name, cls.compiler_version(compiler))
        library = ctypes.CDLL(str(target))
        vector = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
        library.kf.restype = ctypes.c_double
        library.kf.argtypes = [ctypes.c_int, ctypes.c_int, vector, vector, vector, vector, vector, ctypes.c_double,
                               ctypes.c_int, vector, vector]
        _loaded_libraries[key] = library.kf
        return library.kf

    @classmethod
    def identify(cls, settings):
        """Compiler, command and checksum of the library that the C core uses on this machine.

        settings: FilterSettings. Compiles the library if it does not exist yet (as the first call of the
        filter would). The paths of the command are reduced to the file name, so the manifest does not depend
        on the user's folder.
        """
        cls.load(settings.compiler, settings.compile_options, settings.libraries)
        file = cls.library_file(settings.compiler, settings.compile_options, settings.libraries)
        command = cls.compile_command(settings.compiler, settings.compile_options, settings.libraries,
                                      C_SOURCE.name, file.name)
        return CompiledCore(compiler_version=cls.compiler_version(settings.compiler), command=" ".join(command),
                            file=file.name, sha256=RunManifest.checksum(file))

    @classmethod
    def is_available(cls, settings):
        """True if the C core compiles on this machine (used by the tests to decide what to compare)."""
        try:
            cls.load(settings.compiler, settings.compile_options, settings.libraries)
        except ConfigurationError:
            return False
        return True


class CompiledKalmanFilter:
    """C core: same interface as TwoSeriesKalmanFilter.numpy_core."""

    def __init__(self, compiler, options, libraries):
        self._kf = KalmanCoreBuilder.load(compiler, options, libraries)

    def __call__(self, means, mean_variances, transition, shock_covariance, observation, initial_variance,
                 periods_out_of_likelihood):
        dimension = len(transition)
        if dimension > MAXIMUM_STATE_DIMENSION:
            raise ValueError(f"kf.c accepts a state of dimension up to {MAXIMUM_STATE_DIMENSION}; got {dimension}")
        state = np.empty(dimension)
        state_covariance = np.empty((dimension, dimension))
        log_likelihood = self._kf(len(means), dimension, means, mean_variances, transition, shock_covariance,
                                  observation, initial_variance, periods_out_of_likelihood, state,
                                  state_covariance.reshape(-1))
        return log_likelihood, state, state_covariance


class TwoSeriesKalmanFilter:
    """Factory of the filter cores and the NumPy core."""

    @staticmethod
    def numpy_core(means, mean_variances, transition, shock_covariance, observation, initial_variance,
                   periods_out_of_likelihood):
        """Kalman filter of two series; returns (log-likelihood, final filtered state and covariance).

        Implements the prediction (2.26), the correction (2.27) and the log-likelihood (2.28), with the choices
        of kf.c: null initial state and initial covariance initial_variance * I on every state; prediction in
        every period but the first; inverse of F_t (2 x 2) in closed form; corrected covariance in the Joseph
        form, (I - KC) P (I - KC)' + K H K', equal to (I - KC) P of (2.27) in exact arithmetic; term of (2.28)
        added only in the periods of index (from zero) greater than or equal to periods_out_of_likelihood. If
        det F_t is not positive, returns minus infinity.

        means: (n_periods, 2), means of the control and of the treatment; mean_variances: (n_periods, 2),
        diagonal of H_t of equation (2.25); transition, shock_covariance: (m, m), the latter already in the
        state dimension (R Q R'); observation: (2, m), matrix C of equation (2.24).
        """
        dimension = len(transition)
        state = np.zeros(dimension)
        state_covariance = np.eye(dimension) * initial_variance
        identity = np.eye(dimension)
        log_likelihood = 0.0
        for t in range(len(means)):
            if t > 0:
                state = transition @ state
                state_covariance = transition @ state_covariance @ transition.T + shock_covariance
            innovation = means[t] - observation @ state
            state_observation_covariance = state_covariance @ observation.T
            innovation_covariance = observation @ state_observation_covariance
            innovation_covariance[0, 0] += mean_variances[t, 0]
            innovation_covariance[1, 1] += mean_variances[t, 1]
            determinant = (innovation_covariance[0, 0] * innovation_covariance[1, 1]
                           - innovation_covariance[0, 1] * innovation_covariance[1, 0])
            if not determinant > 0:
                return -math.inf, state, state_covariance
            inverse = np.array([[innovation_covariance[1, 1], -innovation_covariance[0, 1]],
                                [-innovation_covariance[1, 0], innovation_covariance[0, 0]]]) / determinant
            gain = state_observation_covariance @ inverse
            state = state + gain @ innovation
            factor = identity - gain @ observation
            state_covariance = factor @ state_covariance @ factor.T + (gain * mean_variances[t]) @ gain.T
            if t >= periods_out_of_likelihood:
                log_likelihood += -0.5 * (2 * math.log(2 * math.pi) + math.log(determinant)
                                          + innovation @ inverse @ innovation)
        return log_likelihood, state, state_covariance

    @classmethod
    def create(cls, settings):
        """Filter core asked for in [filter] of src/configs/chapter_2.toml (settings: FilterSettings)."""
        if settings.core == "numpy":
            return cls.numpy_core
        return CompiledKalmanFilter(settings.compiler, settings.compile_options, settings.libraries)
