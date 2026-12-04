import numpy as np
import pytest

from src.preprocess import apply_coat, apply_corruption, apply_view


@pytest.fixture
def patterns() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    y, x = np.indices((24, 32))
    mask = ((x - 16) / 13) ** 2 + ((y - 12) / 9) ** 2 <= 1
    light = 120 + 2 * x + y
    first = np.repeat(light[..., None], 3, axis=2).astype(np.uint8)
    first[~mask] = (21, 54, 91)
    second = first.copy()
    first[mask & (x < 9) & (y <= 12)] -= 64
    second[mask & (x > 23) & (y >= 12)] -= 96
    return first, second, mask


def test_views(patterns: tuple[np.ndarray, np.ndarray, np.ndarray]) -> None:
    image, _, mask = patterns
    np.testing.assert_array_equal(apply_view(image, mask, "full"), image)
    foreground = apply_view(image, mask, "foreground")
    np.testing.assert_array_equal(foreground[mask], image[mask])
    background_colors = np.unique(foreground[~mask], axis=0)
    assert background_colors.shape == (1, 3)
    assert np.ptp(background_colors[0]) == 0
    shortcut = apply_view(image, mask, "shortcut")
    np.testing.assert_array_equal(shortcut[~mask], image[~mask])
    assert np.unique(shortcut[mask], axis=0).shape == (1, 3)


def test_coat_and_shortcut_remove_edge_patterns(
    patterns: tuple[np.ndarray, np.ndarray, np.ndarray],
) -> None:
    first, second, mask = patterns
    np.testing.assert_array_equal(
        apply_view(first, mask, "shortcut"), apply_view(second, mask, "shortcut")
    )
    for color in ("solid_black", "solid_white"):
        coat = apply_coat(first, mask, color)
        np.testing.assert_array_equal(coat, apply_coat(second, mask, color))
        np.testing.assert_array_equal(coat[~mask], first[~mask])
        np.testing.assert_array_equal(np.any(coat != first, axis=2), mask)
        assert np.all(coat[12, 8] < coat[12, 24])
        assert np.all(coat[6, 16] < coat[18, 16])
        assert (
            np.all(coat[mask] < 128)
            if color == "solid_black"
            else np.all(coat[mask] > 128)
        )


@pytest.mark.parametrize("kind", ["motion_blur", "dirt", "occlusion"])
def test_corruptions_are_repeatable(
    patterns: tuple[np.ndarray, np.ndarray, np.ndarray], kind: str
) -> None:
    image, _, mask = patterns
    original = image.copy()
    result = apply_corruption(image, mask, kind, seed=13)
    np.testing.assert_array_equal(result, apply_corruption(image, mask, kind, seed=13))
    np.testing.assert_array_equal(image, original)
    assert result.dtype == image.dtype
    assert result.shape == image.shape
    changed = np.any(result != image, axis=2)
    assert changed.any()
    if kind == "occlusion":
        assert changed.sum() == round(0.25 * mask.sum())
    if kind != "motion_blur":
        assert not changed[~mask].any()


@pytest.mark.parametrize("invalid", ["empty", "wrong_shape", "wrong_dtype"])
def test_invalid_masks(
    patterns: tuple[np.ndarray, np.ndarray, np.ndarray], invalid: str
) -> None:
    image, _, mask = patterns
    mask = {
        "empty": np.zeros_like(mask),
        "wrong_shape": mask[:-1],
        "wrong_dtype": mask.astype(np.uint8),
    }[invalid]
    with pytest.raises(ValueError, match="mask"):
        apply_view(image, mask, "full")
    with pytest.raises(ValueError, match="mask"):
        apply_coat(image, mask, "solid_black")
    with pytest.raises(ValueError, match="mask"):
        apply_corruption(image, mask, "occlusion", seed=13)
