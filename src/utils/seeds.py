"""Creation and derivation of seeds. All randomness comes from numpy.random.Generator with a recorded seed."""
import numpy as np


class SeedFactory:
    """Derives independent seed sequences and per-replica seeds from a root seed."""

    @staticmethod
    def child_sequences(root_seed, count):
        """Children of SeedSequence(root_seed), in creation order; child i always has spawn key (i,).

        Creating them all up front lets a run skip finished scenarios without shifting the seeds of the rest.
        """
        return np.random.SeedSequence(root_seed).spawn(count)

    @staticmethod
    def replica_seeds(sequence, n_replicas):
        """One integer seed per replica, taken from the sequence with generate_state."""
        return [int(seed) for seed in sequence.generate_state(n_replicas)]

    @staticmethod
    def generator(seed):
        """Random generator from a seed (integer or SeedSequence)."""
        return np.random.default_rng(seed)
