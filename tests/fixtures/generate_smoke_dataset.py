"""Rebuild the synthetic smoke fixture with uv run python tests/fixtures/generate_smoke_dataset.py."""

import csv
from pathlib import Path

import numpy as np
from PIL import Image


def generate(root: Path) -> None:
    groups = (
        "spotted",
        "spotted",
        "solid_black",
        "solid_black",
        "solid_white",
        "solid_white",
    )
    y, x = np.indices((32, 48))
    matches = []
    for identity in range(1, len(groups) + 1):
        for day in (1, 2):
            date = f"2024-01-{day:02}"
            for camera in (1, 2, 3):
                path = Path(
                    "Global", f"camera_{camera}", date, str(identity), "frame.jpg"
                )
                mask = ((x - 23 - camera) / (13 + identity)) ** 2 + (
                    (y - 15 - day) / (6 + camera)
                ) ** 2 <= 1
                light = 125 + x + 2 * y + 3 * identity + 2 * day
                spots = ((x + 2 * identity) // 8 + y // 6) % 4 == 0
                # With 4:4:4 JPEG, keep spots out of blocks shared with the background.
                inside_blocks = mask.reshape(4, 8, 6, 8).all(axis=(1, 3))
                spots &= inside_blocks.repeat(8, axis=0).repeat(8, axis=1)
                image = np.empty((*mask.shape, 3), dtype=np.uint8)
                image[:] = (30 + 7 * camera, 45 + 6 * day, 72)
                image[mask] = (light - 70 * spots)[mask, None]
                jpeg = root / path
                png = (root / "masks" / path).with_suffix(".png")
                jpeg.parent.mkdir(parents=True, exist_ok=True)
                png.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(image).save(jpeg, quality=95, subsampling=0)
                Image.fromarray(mask).save(png)
                matches.append((path.as_posix(), f"{date}-pass-{identity}"))

    with (root / "coat_groups.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("cow_id", "coat_group"))
        writer.writerows(enumerate(groups, 1))
    with (root / "pass_matches.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("relative_path", "pass_id"))
        writer.writerows(sorted(matches))


if __name__ == "__main__":
    generate(Path(__file__).with_name("smoke_dataset"))
