import json
from pathlib import Path
from datetime import datetime

DATA_FILE = Path("data/reports.jsonl")
DATA_FILE.parent.mkdir(parents=True, exist_ok=True)


def save_report(
    telegram_user_id: int,
    telegram_name: str,
    transcription_original: str,
    transcription_clean: str,
    report: dict,
) -> None:

    record = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "telegram_user_id": telegram_user_id,
        "telegram_name": telegram_name,
        "transcription_original": transcription_original,
        "transcription_clean": transcription_clean,
        "report": report,
    }

    with DATA_FILE.open(
        "a",
        encoding="utf-8"
    ) as file:

        file.write(
            json.dumps(
                record,
                ensure_ascii=False
            ) + "\n"
        )