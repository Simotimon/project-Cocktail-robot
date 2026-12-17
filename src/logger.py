"""기록. 근거: docs/requirements.md R-07, docs/functions.md F-17."""

from pathlib import Path


def log(event: dict, path: Path = Path("logs/events.jsonl")) -> None:
    """사건 하나를 JSON 한 줄로 덧붙인다(상태가 바뀔 때마다).

    Args:
        event: 예: {"time": 12.3, "from": "S2", "to": "S3", "why": "잡고 뺌"}. time은 s.
        path: 기록 파일.
    """
    raise NotImplementedError


def write_result(row: dict, path: Path = Path("logs/results.csv")) -> None:
    """한 잔 결과를 CSV 한 줄로 덧붙인다. 파일이 없으면 머리줄부터 쓴다.

    Args:
        row: 예: {"timestamp": ..., "recipe": "daiquiri", "seed": 1, "poured_ml": {...}, "serve_s": 154.9, "ok": True}.
        path: 결과 파일.
    """
    raise NotImplementedError
