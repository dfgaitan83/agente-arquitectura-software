"""Pruebas de ``src/traces.py``: escritura JSONL y tolerancia a errores de E/S."""

import json

from src.traces import Trace, TraceLogger, utc_now_iso


def _trace(query="¿Qué es CQRS?"):
    return Trace(utc_now_iso(), "1", query, "patron", "RAG", None, ["PAT-001"],
                 [{"source": "a.md", "page": "Sección 1", "score": 0.7}], "resp", 1.23)


def test_writes_one_line_per_trace_creating_folders(tmp_path):
    path = tmp_path / "a" / "b" / "traces.jsonl"
    tracer = TraceLogger(path)
    assert tracer.write(_trace("uno")) and tracer.write(_trace("dos"))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(l)["query"] for l in lines] == ["uno", "dos"]


def test_write_failure_returns_false_without_raising(tmp_path):
    folder_as_file = tmp_path / "ocupado"
    folder_as_file.write_text("x")
    assert TraceLogger(folder_as_file / "traces.jsonl").write(_trace()) is False


def test_timestamp_is_iso_utc():
    assert utc_now_iso().endswith("+00:00")
