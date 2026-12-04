import subprocess
from pathlib import Path


def test_cpu_package_and_fixture_paths() -> None:
    import src

    root = Path(__file__).resolve().parents[1]
    assert Path(src.__file__).resolve() == root / "src" / "__init__.py"

    for path in (
        "data/raw/frame.jpg",
        "data/processed/embeddings.npy",
        "experiments/runs/example/checkpoint.pt",
        "experiments/runs/example/embeddings.npy",
    ):
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--quiet", path],
            cwd=root,
            check=False,
        )
        assert result.returncode == 0, path

    fixture = "tests/fixtures/smoke_dataset/Global/camera_1/2024-01-01/1/frame.jpg"
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", "--quiet", fixture],
        cwd=root,
        check=False,
    )
    assert result.returncode == 1, fixture
