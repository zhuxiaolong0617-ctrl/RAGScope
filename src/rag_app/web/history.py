import json
from pathlib import Path

from rag_app.web.schemas import EVALUATION_VALUES, HistoryRecord


class HistoryNotFoundError(LookupError):
    pass


class EvaluationValueError(ValueError):
    pass


class JsonlHistoryStore:
    def __init__(self, path: str | Path = "data/examples/chat_history.jsonl"):
        self.path = Path(path)

    def append(self, record: HistoryRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(_record_to_json(record) + "\n")

    def read_recent(self, *, limit: int = 20) -> list[HistoryRecord]:
        if limit <= 0:
            raise ValueError("limit must be greater than 0.")
        records = self._read_all()
        return list(reversed(records))[:limit]

    def update_evaluation(
        self,
        record_id: str,
        evaluation: str | None,
    ) -> HistoryRecord:
        self._validate_evaluation(evaluation)
        records = self._read_all()
        updated_record: HistoryRecord | None = None
        for index, record in enumerate(records):
            if record.id == record_id:
                updated_record = record.model_copy(update={"evaluation": evaluation})
                records[index] = updated_record
                break
        if updated_record is None:
            raise HistoryNotFoundError(f"History record not found: {record_id}")

        self._write_all(records)
        return updated_record

    def _read_all(self) -> list[HistoryRecord]:
        if not self.path.exists():
            return []

        records: list[HistoryRecord] = []
        with self.path.open("r", encoding="utf-8") as file:
            for line in file:
                line = line.strip().lstrip("\ufeff")
                if not line:
                    continue
                try:
                    records.append(HistoryRecord.model_validate_json(line))
                except (ValueError, json.JSONDecodeError):
                    continue
        return records

    def _write_all(self, records: list[HistoryRecord]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(_record_to_json(record) + "\n")

    def _validate_evaluation(self, evaluation: str | None) -> None:
        if evaluation is not None and evaluation not in EVALUATION_VALUES:
            raise EvaluationValueError(f"Invalid evaluation: {evaluation}")


def _record_to_json(record: HistoryRecord) -> str:
    return json.dumps(record.model_dump(mode="json"), ensure_ascii=False)
