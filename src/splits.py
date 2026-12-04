from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

from .metadata import FrameRecord, _validate_date, _write_records_csv


@dataclass(frozen=True)
class SplitRecord(FrameRecord):
    split: str


def build_splits(
    records: Sequence[FrameRecord], date_to_split: Mapping[str, str]
) -> list[SplitRecord]:
    for day, split in date_to_split.items():
        _validate_date(day)
        if split not in {"train", "val", "test"}:
            raise ValueError(f"Invalid split {split!r} for date {day}")

    content_splits: dict[str, str] = {}
    pass_splits: dict[str, str] = {}
    splits = []
    for record in records:
        _validate_date(record.date)
        if record.date not in date_to_split:
            raise ValueError(f"Missing split assignment for date {record.date}")
        split = date_to_split[record.date]
        if (
            record.pass_id is not None
            and pass_splits.setdefault(record.pass_id, split) != split
        ):
            raise ValueError(f"Pass {record.pass_id!r} crosses splits")
        if content_splits.setdefault(record.sha256, split) != split:
            raise ValueError(f"Repeated content crosses splits: {record.relative_path}")
        splits.append(SplitRecord(**asdict(record), split=split))
    return splits


def write_splits_csv(records: Sequence[SplitRecord], path: Path) -> None:
    _write_records_csv(records, path, SplitRecord)
