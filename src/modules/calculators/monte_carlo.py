"""Generic Monte Carlo runner: replicas over recorded seeds, rates and their Monte Carlo standard errors."""
import math

import numpy as np

from src.utils.seeds import SeedFactory


class MonteCarlo:
    """Runs a replica function over the seeds of a sequence and summarizes the results.

    mapper(function, items, chunk_size) applies the function to each item in order (ParallelMapper).
    """

    def __init__(self, mapper, chunk_size):
        self.mapper = mapper
        self.chunk_size = chunk_size

    def run(self, replica, sequence, n_replicas):
        """Results of replica(seed) for the n_replicas seeds drawn from the sequence, in order."""
        return self.mapper(replica, SeedFactory.replica_seeds(sequence, n_replicas), self.chunk_size)

    @staticmethod
    def summarize(results):
        """Rejection rate (boolean keys) or mean (keys "est_") and the Monte Carlo standard error.

        Rate: standard error sqrt(p (1 - p)/R). Mean: sample standard deviation over sqrt(R) (Section 3.6).
        """
        n_replicas, summary = len(results), {}
        for key in results[0]:
            values = np.array([float(result[key]) for result in results])
            if key.startswith("est_"):
                summary[key] = dict(mean=float(values.mean()),
                                    se=float(values.std(ddof=1) / np.sqrt(n_replicas)), reps=n_replicas)
            else:
                rate = float(values.mean())
                summary[key] = dict(rate=rate, se=float(np.sqrt(rate * (1 - rate) / n_replicas)), reps=n_replicas)
        return summary

    @staticmethod
    def rejection_rate(z, critical_value):
        """Rejection rate |Z| > c and its Monte Carlo standard error, sqrt(p (1 - p)/R)."""
        rate = float(np.mean(np.abs(z) > critical_value))
        standard_error = float(np.sqrt(rate * (1 - rate) / len(z)))
        return rate, standard_error

    @staticmethod
    def limits(error, error_se, power, power_se, quantile):
        """Upper limit of the type I error and lower limit of the power. Equation (3.17)."""
        return error + quantile * error_se, power - quantile * power_se

    @staticmethod
    def margin(rate, n_replicas, quantile):
        """Margin quantile * sqrt(p (1 - p)/R) of the limits of equation (3.17)."""
        return quantile * math.sqrt(rate * (1 - rate) / n_replicas)
