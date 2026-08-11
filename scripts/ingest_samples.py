from pathlib import Path

from app.config import PROJECT_ROOT, Settings
from app.main import build_service


def main() -> None:
    settings = Settings()
    service = build_service(settings)
    sample_dir = PROJECT_ROOT / "data" / "samples"
    for path in sorted(sample_dir.glob("*")):
        if not path.is_file():
            continue
        result = service.ingest_bytes(path.name, path.read_bytes(), "text/markdown")
        print(f"{result.filename}: {result.message}, chunks={result.chunks}")


if __name__ == "__main__":
    main()

