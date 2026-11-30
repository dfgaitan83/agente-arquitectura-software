"""
Requisito del autor: TODO el corpus del RAG debe estar en español.

Se comprobó que los documentos en inglés no ayudan a este agente: el modelo de
embeddings (all-MiniLM-L6-v2) no conecta preguntas en español con texto en inglés,
así que un PDF en inglés nunca se recuperaba y además diluía el índice (ver
ADR-002). Esta prueba hace fallar pytest si se agrega un documento en otro idioma.
"""

import re
from pathlib import Path

import pytest

from src.rag import EXCLUDED_FILES, SUPPORTED_EXTENSIONS, load_corpus

CORPUS_DIR = Path(__file__).resolve().parent.parent / "data" / "corpus"
MIN_SPANISH_RATIO = 0.80

_ES = frozenset("de la que el en los las del se por una para con es como más pero sus este esta entre sobre también".split())
_EN = frozenset("the of and to in is that for with as are this be by on from or which can an".split())

FILES = sorted(p for p in CORPUS_DIR.rglob("*")
               if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS and p.name not in EXCLUDED_FILES)


def spanish_ratio(text: str) -> float:
    """Proporción de palabras vacías españolas frente a inglesas (heurística simple y explicable)."""
    words = re.findall(r"[a-záéíóúñ]+", text.lower())
    es, en = sum(w in _ES for w in words), sum(w in _EN for w in words)
    return es / (es + en) if es + en else 0.0


def test_ratio_heuristic():
    assert spanish_ratio("La arquitectura de la aplicación es la base del sistema") > 0.9
    assert spanish_ratio("The architecture of the system is the basis for the design") < 0.1


@pytest.fixture(scope="module")
def corpus_text_by_file():
    sections, _ = load_corpus(CORPUS_DIR)
    texts: dict[str, list[str]] = {}
    for s in sections:
        texts.setdefault(s.source, []).append(s.text)
    return {k: " ".join(v) for k, v in texts.items()}


@pytest.mark.parametrize("path", FILES, ids=[p.relative_to(CORPUS_DIR).as_posix() for p in FILES])
def test_every_corpus_document_is_in_spanish(path, corpus_text_by_file):
    source = path.relative_to(CORPUS_DIR).as_posix()
    ratio = spanish_ratio(corpus_text_by_file[source])
    assert ratio >= MIN_SPANISH_RATIO, f"{source} parece no estar en español ({ratio:.0%})"
