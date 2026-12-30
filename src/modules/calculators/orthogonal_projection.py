"""Orthogonal projection on the column space of a matrix: P_Z = Z (Z'Z)^{-1} Z' and M_Z = I - P_Z."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ProjectionDecomposition:
    """A vector split in its projection on col(Z) and its orthogonal component (equation (A.7))."""

    vector: np.ndarray
    projection: np.ndarray       # P_Z vector, in col(Z)
    residual: np.ndarray         # M_Z vector, orthogonal to col(Z)
    projector: np.ndarray        # P_Z
    annihilator: np.ndarray      # M_Z


class OrthogonalProjection:
    def __init__(self, z):
        """z: matrix whose columns span the space (full column rank)."""
        self.z = np.asarray(z, dtype=float)
        self.projector = self.z @ np.linalg.solve(self.z.T @ self.z, self.z.T)
        self.annihilator = np.eye(self.z.shape[0]) - self.projector

    def decompose(self, vector):
        vector = np.asarray(vector, dtype=float)
        return ProjectionDecomposition(vector=vector, projection=self.projector @ vector,
                                       residual=self.annihilator @ vector, projector=self.projector,
                                       annihilator=self.annihilator)
