"""Check that a built wheel contains the exact canonical configuration inputs."""

from pathlib import Path
import sys
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[2]
CONFIGS = ROOT / "configs"
PREFIX = "mrpc_sim/_resources/configs/"


def verify(wheel: Path) -> None:
    expected = {
        PREFIX + path.relative_to(CONFIGS).as_posix(): path
        for path in CONFIGS.rglob("*")
        if path.is_file()
    }
    if not expected:
        raise RuntimeError("No canonical configurations found")
    with ZipFile(wheel) as archive:
        actual = [
            name for name in archive.namelist()
            if name.startswith(PREFIX) and not name.endswith("/")
        ]
        if len(actual) != len(set(actual)):
            raise RuntimeError(f"Duplicate bundled resources in {wheel}")
        missing = sorted(expected.keys() - set(actual))
        extra = sorted(set(actual) - expected.keys())
        if missing or extra:
            raise RuntimeError(f"{wheel}: missing={missing}, extra={extra}")
        for name, path in expected.items():
            if archive.read(name) != path.read_bytes():
                raise RuntimeError(f"{wheel}: resource bytes differ: {name}")
        for package in ("mrpc_sim", "mrpc_analysis"):
            source = ROOT / "software/src" / package
            for path in source.rglob("*.py"):
                name = package + "/" + path.relative_to(source).as_posix()
                if archive.read(name) != path.read_bytes():
                    raise RuntimeError(f"{wheel}: source bytes differ: {name}")
    print(f"{wheel}: {len(expected)} canonical resources and Python sources match")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: verify_distribution.py WHEEL [WHEEL ...]")
    for argument in sys.argv[1:]:
        verify(Path(argument))
