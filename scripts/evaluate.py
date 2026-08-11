from __future__ import annotations

import json

from app.config import PROJECT_ROOT, Settings
from app.main import build_service


def main() -> None:
    settings = Settings()
    service = build_service(settings)
    sample_dir = PROJECT_ROOT / "data" / "samples"
    for path in sample_dir.glob("*.md"):
        service.ingest_bytes(path.name, path.read_bytes(), "text/markdown")

    questions = json.loads(
        (PROJECT_ROOT / "data" / "evaluation" / "questions.json").read_text(encoding="utf-8")
    )
    hits_at_k = 0
    reciprocal_rank = 0.0
    details = []
    for item in questions:
        hits = service.store.search(item["question"], settings.top_k_default)
        filenames = [str(hit.metadata.get("filename")) for hit in hits]
        try:
            rank = filenames.index(item["expected_source"]) + 1
        except ValueError:
            rank = 0
        hits_at_k += int(rank > 0)
        reciprocal_rank += 1.0 / rank if rank else 0.0
        details.append({"question": item["question"], "rank": rank, "retrieved": filenames})

    total = len(questions)
    report = {
        "embedding_provider": settings.embedding_provider,
        "top_k": settings.top_k_default,
        "questions": total,
        "recall_at_k": round(hits_at_k / total, 4),
        "mrr": round(reciprocal_rank / total, 4),
        "details": details,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

