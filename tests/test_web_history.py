import json

import pytest

from rag_app.web.history import (
    EvaluationValueError,
    HistoryNotFoundError,
    JsonlHistoryStore,
)
from rag_app.web.schemas import HistoryRecord


def make_record(record_id: str, question: str = "Q") -> HistoryRecord:
    return HistoryRecord(
        id=record_id,
        created_at=f"2026-05-26T10:00:0{record_id[-1]}+08:00",
        question=question,
        answer="A [1]",
        sources=[{"source": "data/raw/plan.docx", "page": None}],
        original_query=question,
        rewritten_query=question,
        retrieved=[
            {
                "rank": 1,
                "text": "evidence",
                "source": "data/raw/plan.docx",
                "page": None,
                "chunk_index": 1,
                "score": 0.1,
                "rerank_score": 0.2,
            }
        ],
        evaluation=None,
    )


def test_read_recent_returns_empty_when_file_missing(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")

    assert store.read_recent() == []


def test_append_then_read_recent_returns_newest_first(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    first = make_record("record-1", "first")
    second = make_record("record-2", "second")

    store.append(first)
    store.append(second)

    records = store.read_recent(limit=20)

    assert [record.id for record in records] == ["record-2", "record-1"]


def test_read_recent_respects_limit(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))
    store.append(make_record("record-2"))
    store.append(make_record("record-3"))

    records = store.read_recent(limit=2)

    assert [record.id for record in records] == ["record-3", "record-2"]


def test_update_evaluation_rewrites_matching_record(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))
    store.append(make_record("record-2"))

    updated = store.update_evaluation("record-1", "PASS")

    assert updated.id == "record-1"
    assert updated.evaluation == "PASS"
    records = {record.id: record for record in store.read_recent(limit=20)}
    assert records["record-1"].evaluation == "PASS"
    assert records["record-2"].evaluation is None


def test_update_evaluation_can_clear_mark(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    record = make_record("record-1")
    record.evaluation = "FAIL"
    store.append(record)

    updated = store.update_evaluation("record-1", None)

    assert updated.evaluation is None


def test_update_unknown_record_raises_not_found(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))

    with pytest.raises(HistoryNotFoundError):
        store.update_evaluation("missing", "PASS")


def test_invalid_evaluation_is_rejected(tmp_path):
    store = JsonlHistoryStore(tmp_path / "chat_history.jsonl")
    store.append(make_record("record-1"))

    with pytest.raises(EvaluationValueError):
        store.update_evaluation("record-1", "GOOD")


def test_malformed_jsonl_lines_are_skipped(tmp_path):
    path = tmp_path / "chat_history.jsonl"
    valid = make_record("record-1").model_dump()
    text = "not json\n" + json.dumps(valid, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")
    store = JsonlHistoryStore(path)

    records = store.read_recent()

    assert [record.id for record in records] == ["record-1"]


def test_utf8_bom_at_file_start_is_accepted(tmp_path):
    path = tmp_path / "chat_history.jsonl"
    valid = make_record("record-1").model_dump()
    text = json.dumps(valid, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8-sig")
    store = JsonlHistoryStore(path)

    records = store.read_recent()

    assert [record.id for record in records] == ["record-1"]
