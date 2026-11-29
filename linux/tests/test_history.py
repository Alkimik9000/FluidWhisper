"""Tests for SQLite dictation history store."""

from __future__ import annotations

from pathlib import Path

from fluidvoice_linux.storage.history import HistoryStore


def test_history_add_search_delete_clear(tmp_path: Path) -> None:
    store = HistoryStore(db_path=tmp_path / "history.db")

    id1 = store.add_entry(
        raw_text="um hello world",
        final_text="Hello, world.",
        stt_provider="local_whisper",
        stt_model="whisper-large-v3-turbo-F16.bin",
        llm_provider="openai",
        llm_model="gpt-4o-mini",
        audio_duration_s=1.8,
        total_latency_ms=420.0,
    )
    id2 = store.add_entry(
        raw_text="second note about cuda",
        final_text="Second note about CUDA.",
        stt_provider="groq",
        stt_model="whisper-large-v3-turbo",
    )

    entries = store.list_entries()
    assert len(entries) == 2
    assert entries[0].id == id2
    assert entries[1].id == id1

    cuda_hits = store.list_entries(search="CUDA")
    assert len(cuda_hits) == 1
    assert cuda_hits[0].id == id2

    store.delete_entry(id1)
    assert len(store.list_entries()) == 1

    store.clear()
    assert store.list_entries() == []
