"""Applies a function to a list of items, serially or in parallel processes.

The result does not depend on the number of processes: each item carries its own seed and the results come
back in the order of the items (multiprocessing.Pool.map).
"""
from multiprocessing import Pool


class ParallelMapper:
    """mapper(function, items, chunk_size) returns [function(item) for item in items], in order.

    With n_processes > 1 it uses a process pool, opened once and reused (use it as a context manager).
    """

    def __init__(self, n_processes):
        self.n_processes = max(1, int(n_processes))
        self._pool = None

    def __enter__(self):
        if self.n_processes > 1:
            self._pool = Pool(self.n_processes)
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        if self._pool is not None:
            if exc_type is None:
                self._pool.close()
            else:
                self._pool.terminate()
            self._pool.join()
            self._pool = None
        return False

    def __call__(self, function, items, chunk_size):
        if self._pool is None:
            return [function(item) for item in items]
        return self._pool.map(function, items, chunksize=chunk_size)
