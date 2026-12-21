"""Stationary bootstrap (Politis and Romano 1994) of joint monthly log changes of copper (USD) and USD/PLN."""

from __future__ import annotations

import numpy as np


def sb_indices(n_obs: int, length: int, mean_block: float, rng: np.random.Generator) -> np.ndarray:
    """One stationary-bootstrap index sequence: blocks of geometric length (mean `mean_block`), wrapping around."""
    idx = np.empty(length, dtype=int)
    idx[0] = rng.integers(n_obs)
    jumps = rng.random(length) < 1.0 / mean_block
    starts = rng.integers(n_obs, size=length)
    for t in range(1, length):
        idx[t] = starts[t] if jumps[t] else (idx[t - 1] + 1) % n_obs
    return idx


def paths(log_changes: np.ndarray, start_levels: np.ndarray, horizon: int, n_paths: int, mean_block: float,
          rng: np.random.Generator) -> np.ndarray:
    """Level paths (n_paths x horizon x k) from rows of `log_changes` (n_obs x k) resampled jointly."""
    n_obs, k = log_changes.shape
    out = np.empty((n_paths, horizon, k))
    for i in range(n_paths):
        draws = log_changes[sb_indices(n_obs, horizon, mean_block, rng)]
        out[i] = start_levels * np.exp(np.cumsum(draws, axis=0))
    return out
