"""Deterministic RGB transforms for the CPU smoke protocol."""

import numpy as np


def _validate(image: np.ndarray, mask: np.ndarray) -> None:
    if image.ndim != 3 or image.shape[2] != 3 or image.dtype != np.uint8:
        raise ValueError("image must be an H×W×3 RGB uint8 array")
    if mask.shape != image.shape[:2] or mask.dtype != np.bool_ or not mask.any():
        raise ValueError("mask must be a nonempty H×W boolean foreground mask")


def apply_view(image: np.ndarray, mask: np.ndarray, mode: str) -> np.ndarray:
    _validate(image, mask)
    result = image.copy()
    if mode == "foreground":
        result[~mask] = 128
    elif mode == "shortcut":
        result[mask] = 128
    elif mode != "full":
        raise ValueError(f"unknown view mode: {mode}")
    return result


def apply_coat(image: np.ndarray, mask: np.ndarray, color: str) -> np.ndarray:
    _validate(image, mask)
    bases = {"solid_black": 32, "solid_white": 224}
    if color not in bases:
        raise ValueError(f"unknown coat color: {color}")

    # Shortcut: an affine light field for piecewise-flat fixture patterns.
    # Validate a replacement illumination model and mask boundaries on real frames.
    luminance = image.mean(axis=2)
    horizontal = np.diff(luminance, axis=1)[mask[:, 1:] & mask[:, :-1]]
    vertical = np.diff(luminance, axis=0)[mask[1:] & mask[:-1]]
    dx = np.median(horizontal) if horizontal.size else 0
    dy = np.median(vertical) if vertical.size else 0
    y, x = np.nonzero(mask)
    plane = x * dx + y * dy
    light = np.clip(plane + np.median(luminance[mask] - plane), 0, 255)
    shade = np.rint(bases[color] + (light - 128) / 5).astype(np.uint8)

    result = image.copy()
    result[mask] = shade[:, None]
    return result


def apply_corruption(
    image: np.ndarray, mask: np.ndarray, kind: str, seed: int
) -> np.ndarray:
    _validate(image, mask)
    if kind == "motion_blur":
        width = image.shape[1]
        padded = np.pad(image, ((0, 0), (2, 2), (0, 0)), mode="edge")
        total = sum(
            padded[:, offset : offset + width].astype(np.uint16) for offset in range(5)
        )
        return ((total + 2) // 5).astype(np.uint8)

    rng = np.random.default_rng(seed)
    result = image.copy()
    y, x = np.nonzero(mask)
    if kind == "dirt":
        center = rng.integers(len(y))
        radius = max(1, round(0.2 * np.sqrt(len(y))))
        blob = (y - y[center]) ** 2 + (x - x[center]) ** 2 <= radius**2
        result[y[blob], x[blob]] = (92, 63, 38)
    elif kind == "occlusion":
        columns = x if rng.integers(2) == 0 else -x
        edge = np.argsort(columns, kind="stable")[: round(0.25 * len(y))]
        result[y[edge], x[edge]] = 0
    else:
        raise ValueError(f"unknown corruption: {kind}")
    return result
