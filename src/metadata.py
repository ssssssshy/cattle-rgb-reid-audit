import csv
import hashlib
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, fields, replace
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class FrameRecord:
    cow_id: str
    coat_group: str
    camera_id: str
    date: str
    source_dataset: str
    relative_path: str
    sha256: str
    sync_status: str
    pass_id: str | None


def index_dataset(root: Path) -> list[FrameRecord]:
    root = root.resolve()
    records = []
    for path in root.glob("Global/camera_[123]/*/*/*.jpg"):
        _, camera_id, day, cow_id, _ = path.relative_to(root).parts
        if path.is_file() and path.resolve() == path:
            _validate_date(day)
            records.append(_frame_record(root, path, camera_id, day, cow_id))
    return sorted(records, key=lambda record: record.relative_path)


def _validate_date(day: str) -> None:
    try:
        if date.fromisoformat(day).isoformat() == day:
            return
    except (TypeError, ValueError):
        pass
    raise ValueError(f"Expected a calendar date in YYYY-MM-DD format, got {day!r}")


def _frame_record(
    root: Path, path: Path, camera_id: str, day: str, cow_id: str
) -> FrameRecord:
    with path.open("rb") as file:
        sha256 = hashlib.file_digest(file, "sha256").hexdigest()
    return FrameRecord(
        cow_id=cow_id,
        coat_group="unassigned",
        camera_id=camera_id,
        date=day,
        source_dataset="MultiCamCows2024",
        relative_path=path.relative_to(root).as_posix(),
        sha256=sha256,
        sync_status="session_only",
        pass_id=None,
    )


def assign_pass_ids(
    records: Sequence[FrameRecord], matches: Mapping[str, str]
) -> list[FrameRecord]:
    unknown_paths = matches.keys() - {record.relative_path for record in records}
    if unknown_paths:
        raise ValueError(f"Unknown pass manifest path: {min(unknown_paths)}")

    observations: dict[str, tuple[str, str]] = {}
    assigned = []
    for record in records:
        if record.relative_path in matches:
            pass_id = matches[record.relative_path]
            if not pass_id.strip():
                raise ValueError(f"Empty pass ID for {record.relative_path}")
            record = replace(record, pass_id=pass_id, sync_status="confirmed")
        if record.pass_id is not None:
            identity = (record.date, record.cow_id)
            if observations.setdefault(record.pass_id, identity) != identity:
                raise ValueError(
                    f"Pass {record.pass_id!r} spans multiple dates or cow IDs"
                )
        assigned.append(record)
    return assigned


def write_metadata_csv(records: Sequence[FrameRecord], path: Path) -> None:
    _write_records_csv(records, path, FrameRecord)


def _write_records_csv(
    records: Sequence[FrameRecord], path: Path, record_type: type[FrameRecord]
) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[field.name for field in fields(record_type)],
            lineterminator="\n",
        )
        writer.writeheader()
        for record in sorted(records, key=lambda record: record.relative_path):
            writer.writerow(asdict(record))
