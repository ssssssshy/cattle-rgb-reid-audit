import csv
import hashlib
from pathlib import Path

import pytest

from src.metadata import FrameRecord, assign_pass_ids, index_dataset, write_metadata_csv


def write_frame(root: Path, relative_path: str) -> str:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(relative_path.encode())
    return relative_path


def test_index_includes_only_allowed_paths_in_order(tmp_path: Path) -> None:
    root = tmp_path / "dataset"
    accepted = [
        write_frame(root, f"Global/camera_{camera}/2024-01-01/001/frame.jpg")
        for camera in (3, 1, 2)
    ]
    for path in (
        "Pseudo/camera_1/2024-01-01/001/frame.jpg",
        "Global/camera_0/2024-01-01/001/frame.jpg",
        "Global/camera_4/2024-01-01/001/frame.jpg",
        "Global/camera_1/2024-01-01/001/frame.png",
        "Global/camera_1/2024-01-01/001/subdir/frame.jpg",
    ):
        write_frame(root, path)
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(b"outside")
    (root / "Global/camera_1/2024-01-01/001/outside.jpg").symlink_to(outside)
    write_frame(tmp_path, "outside_day/001/frame.jpg")
    (root / "Global/camera_2/2024-01-02").symlink_to(
        tmp_path / "outside_day", target_is_directory=True
    )

    records = index_dataset(root)
    assert [record.relative_path for record in records] == sorted(accepted)
    assert records[0] == FrameRecord(
        cow_id="001",
        coat_group="unassigned",
        camera_id="camera_1",
        date="2024-01-01",
        source_dataset="MultiCamCows2024",
        relative_path=accepted[1],
        sha256=hashlib.sha256(accepted[1].encode()).hexdigest(),
        sync_status="session_only",
        pass_id=None,
    )


def test_index_leaves_every_raw_coat_group_unassigned(tmp_path: Path) -> None:
    for cow_id in ("001", "002", "003", "004"):
        write_frame(tmp_path, f"Global/camera_1/2024-01-01/{cow_id}/frame.jpg")
    (tmp_path / "coat_groups.csv").write_text(
        "cow_id,coat_group\n001,spotted\n002,solid_black\n003,solid_white\n",
        encoding="utf-8",
    )
    assert [record.coat_group for record in index_dataset(tmp_path)] == [
        "unassigned"
    ] * 4


def test_ambiguous_frames_do_not_gain_pass_id(tmp_path: Path) -> None:
    for camera in (1, 2):
        write_frame(tmp_path, f"Global/camera_{camera}/2024-01-01/001/same-name.jpg")
    records = assign_pass_ids(index_dataset(tmp_path), {})
    assert len(records) == 2
    assert all(record.pass_id is None for record in records)


def test_index_accepts_bristol_layout_without_inferring_passes(tmp_path: Path) -> None:
    paths = [
        write_frame(tmp_path, f"2023Aug14/001/00024_{camera}.jpg")
        for camera in (3, 1, 2)
    ]
    for path in (
        "2023Aug14/001/00024_0.jpg",
        "2023Aug14/001/00024_4.jpg",
        "2023Aug14/001/24_2.jpg",
        "Pseudo/2023Aug14/001/00024_1.jpg",
    ):
        write_frame(tmp_path, path)
    records = index_dataset(tmp_path)
    assert [record.relative_path for record in records] == sorted(paths)
    assert [record.camera_id for record in records] == [
        "camera_1",
        "camera_2",
        "camera_3",
    ]
    assert {record.date for record in records} == {"2023-08-14"}
    assert all(record.pass_id is None for record in records)
    assert {record.sync_status for record in records} == {"session_only"}
    assert {record.coat_group for record in records} == {"unassigned"}


def test_confirmed_pass_links_three_cameras_and_keeps_date(tmp_path: Path) -> None:
    paths = [
        write_frame(tmp_path, f"Global/camera_{camera}/2024-01-01/001/frame.jpg")
        for camera in (1, 2, 3)
    ]
    unmatched = write_frame(tmp_path, "Global/camera_3/2024-01-01/001/unmatched.jpg")
    records = index_dataset(tmp_path)
    confirmed = assign_pass_ids(records, dict.fromkeys(paths, "pass-1"))
    assert len(confirmed) == 4
    assert {record.pass_id for record in confirmed[:3]} == {"pass-1"}
    assert {record.date for record in confirmed} == {"2024-01-01"}
    assert {record.sync_status for record in confirmed[:3]} == {"confirmed"}
    assert confirmed[-1] == records[-1]
    assert all(record.pass_id is None for record in records)

    output = tmp_path / "metadata.csv"
    write_metadata_csv(confirmed[::-1], output)
    with output.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [row["relative_path"] for row in rows] == [*paths, unmatched]
    assert [row["pass_id"] for row in rows] == ["pass-1"] * 3 + [""]


@pytest.mark.parametrize("date,cow_id", [("2024-01-02", "001"), ("2024-01-01", "002")])
def test_manifest_rejects_reused_pass_key(
    tmp_path: Path, date: str, cow_id: str
) -> None:
    first = write_frame(tmp_path, "Global/camera_1/2024-01-01/001/one.jpg")
    second = write_frame(tmp_path, f"Global/camera_2/{date}/{cow_id}/two.jpg")
    with pytest.raises(ValueError, match="pass-1"):
        assign_pass_ids(index_dataset(tmp_path), {first: "pass-1", second: "pass-1"})


def test_manifest_rejects_unknown_frame(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="missing.jpg"):
        assign_pass_ids(index_dataset(tmp_path), {"missing.jpg": "pass-1"})
