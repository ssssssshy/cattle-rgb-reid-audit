import csv
from dataclasses import replace
from pathlib import Path

import pytest

from src.metadata import assign_pass_ids, index_dataset
from src.splits import build_splits, write_splits_csv


@pytest.fixture
def date_to_split() -> dict[str, str]:
    return dict(
        zip(("2024-01-01", "2024-01-02", "2024-01-03"), ("train", "val", "test"))
    )


def test_splits_keep_dates_and_passes_together(
    tmp_path: Path, date_to_split: dict[str, str]
) -> None:
    matches = {}
    for date in date_to_split:
        for camera in (1, 2, 3):
            relative = f"Global/camera_{camera}/{date}/001/frame.jpg"
            path = tmp_path / relative
            path.parent.mkdir(parents=True)
            path.write_bytes(relative.encode())
            matches[relative] = f"pass-{date}"

    records = assign_pass_ids(index_dataset(tmp_path), matches)
    splits = build_splits(records, date_to_split)
    assert len(splits) == 9
    for date, split in date_to_split.items():
        rows = [row for row in splits if row.split == split]
        assert len(rows) == 3
        assert {row.date for row in rows} == {date}
        assert {row.pass_id for row in rows} == {f"pass-{date}"}

    output = tmp_path / "splits.csv"
    write_splits_csv(splits[::-1], output)
    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [row["relative_path"] for row in rows] == sorted(matches)
    assert all(row["split"] == date_to_split[row["date"]] for row in rows)


@pytest.fixture
def two_frame_paths(tmp_path: Path) -> list[Path]:
    paths = [
        tmp_path / "Global/camera_1/2024-01-01/001/first.jpg",
        tmp_path / "Global/camera_2/2024-01-02/001/second.jpg",
    ]
    for path in paths:
        path.parent.mkdir(parents=True)
        path.write_bytes(path.name.encode())
    return paths


def test_split_rejects_repeated_content(
    tmp_path: Path, two_frame_paths: list[Path], date_to_split: dict[str, str]
) -> None:
    two_frame_paths[1].write_bytes(two_frame_paths[0].read_bytes())
    with pytest.raises(ValueError, match="content"):
        build_splits(index_dataset(tmp_path), date_to_split)


def test_split_rejects_pass_crossing_splits(
    tmp_path: Path, two_frame_paths: list[Path], date_to_split: dict[str, str]
) -> None:
    records = [
        replace(record, pass_id="reused-pass", sync_status="confirmed")
        for record in index_dataset(tmp_path)
    ]
    with pytest.raises(ValueError, match="reused-pass"):
        build_splits(records, date_to_split)


@pytest.mark.parametrize("mapping", [{}, {"2024-01-01": "holdout"}])
def test_split_rejects_missing_or_invalid_assignment(
    tmp_path: Path, two_frame_paths: list[Path], mapping: dict[str, str]
) -> None:
    with pytest.raises(ValueError, match="2024-01-01"):
        build_splits(index_dataset(tmp_path), mapping)


@pytest.mark.parametrize("day", ["2023-8-14", "2023Aug14", "20230814", "2023-02-29"])
def test_split_rejects_noncanonical_date_map_keys(day: str) -> None:
    with pytest.raises(ValueError, match=rf"YYYY-MM-DD.*{day}"):
        build_splits([], {"2023-08-14": "train", day: "test"})


def test_split_rejects_noncanonical_date_in_supplied_record(
    tmp_path: Path, two_frame_paths: list[Path], date_to_split: dict[str, str]
) -> None:
    first, second = index_dataset(tmp_path)
    with pytest.raises(ValueError, match=r"YYYY-MM-DD.*2024-1-01"):
        build_splits([first, replace(second, date="2024-1-01")], date_to_split)
