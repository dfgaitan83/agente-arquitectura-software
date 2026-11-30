"""
Pruebas de ``src/rag.py``.

- Pruebas unitarias (rápidas, sin modelo): lectura de Markdown/PDF/TXT, chunking,
  metadatos obligatorios (source, page) e IDs deterministas.
- Pruebas de integración (marcadas ``integration``): indexan un corpus temporal
  con el modelo real all-MiniLM-L6-v2 y una ChromaDB temporal, y verifican que la
  búsqueda top-k devuelve la fuente y la sección correctas.

Ejecutar:
    pytest tests/test_rag.py                     # todo
    pytest tests/test_rag.py -m "not integration"   # solo unitarias (sin modelo)
"""

import re
from pathlib import Path

import pytest

from src.rag import (
    CHUNK_SIZE,
    MIN_CHUNK_CHARS,
    Chunk,
    RagIndex,
    RetrievedChunk,
    build_chunks,
    chunk_text,
    format_context,
    load_corpus,
    read_markdown,
    read_pdf,
    read_text,
)

MARKDOWN_DOC = """# Patrones de prueba

> Fuente base: nota de procedencia que no debe indexarse.

Texto introductorio del documento de prueba.

## 1. Circuit Breaker

El circuit breaker tiene tres estados: cerrado, abierto y semiabierto. Evita fallas en cascada.

## 2. Saga

Una saga es una secuencia de transacciones locales con compensaciones ante fallos.
"""


def _write_minimal_pdf(path: Path, pages: list[str]) -> None:
    """
    Genera un PDF válido mínimo (una línea de texto por página) sin librerías
    externas, construyendo los objetos y la tabla xref a mano.
    """
    objects = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + 2 * i} 0 R" for i in range(len(pages)))
    objects.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(pages)} >>")
    font_id = 3 + 2 * len(pages)
    for i, text in enumerate(pages):
        content_id = 4 + 2 * i
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {font_id} 0 R >> >> /Contents {content_id} 0 R >>"
        )
        stream = f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")

    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1")
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode("latin-1")
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode(
        "latin-1"
    )
    path.write_bytes(bytes(out))


# ---------------------------------------------------------------------------
# Lectura de documentos
# ---------------------------------------------------------------------------
class TestReaders:
    def test_markdown_splits_by_level2_headings_with_exact_section_labels(self, tmp_path):
        path = tmp_path / "doc.md"
        path.write_text(MARKDOWN_DOC, encoding="utf-8")

        sections = read_markdown(path, "doc.md")

        assert [s.page for s in sections] == [
            "Sección 0: Introducción",
            "Sección 1: Circuit Breaker",
            "Sección 2: Saga",
        ]
        assert all(s.source == "doc.md" and s.title == "Patrones de prueba" for s in sections)
        assert "semiabierto" in sections[1].text

    def test_markdown_preamble_drops_title_and_blockquote(self, tmp_path):
        path = tmp_path / "doc.md"
        path.write_text(MARKDOWN_DOC, encoding="utf-8")

        intro = read_markdown(path, "doc.md")[0]

        assert intro.text == "Texto introductorio del documento de prueba."

    def test_markdown_without_headings_is_single_intro_section(self, tmp_path):
        path = tmp_path / "plano.md"
        path.write_text("# Título\n\nSolo un párrafo.", encoding="utf-8")
        assert [s.page for s in read_markdown(path, "plano.md")] == ["Sección 0: Introducción"]

    def test_pdf_creates_one_section_per_page_numbered_from_one(self, tmp_path):
        path = tmp_path / "manual.pdf"
        _write_minimal_pdf(path, ["Disponibilidad en serie", "Disponibilidad en paralelo"])

        sections = read_pdf(path, "manual.pdf")

        assert [s.page for s in sections] == ["Página 1", "Página 2"]
        assert "paralelo" in sections[1].text
        assert all(s.doc_type == "pdf" and s.source == "manual.pdf" for s in sections)

    def test_text_file_is_single_section(self, tmp_path):
        path = tmp_path / "nota.txt"
        path.write_text("Contenido   con\n\nespacios", encoding="utf-8")
        sections = read_text(path, "nota.txt")
        assert len(sections) == 1 and sections[0].text == "Contenido con espacios"

    def test_load_corpus_is_recursive_excludes_fuentes_and_unsupported(self, tmp_path):
        (tmp_path / "sub").mkdir()
        (tmp_path / "a.md").write_text(MARKDOWN_DOC, encoding="utf-8")
        (tmp_path / "sub" / "b.txt").write_text("Texto del subdirectorio.", encoding="utf-8")
        (tmp_path / "FUENTES.md").write_text("# Fuentes\n\n## 1. Ref\n\nLibro.", encoding="utf-8")
        (tmp_path / "imagen.png").write_bytes(b"\x89PNG")

        sections, files = load_corpus(tmp_path)

        assert files == 2
        assert {s.source for s in sections} == {"a.md", "sub/b.txt"}

    def test_load_corpus_missing_folder_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_corpus(tmp_path / "no_existe")

    def test_corrupt_file_is_skipped_without_aborting(self, tmp_path):
        (tmp_path / "roto.pdf").write_bytes(b"esto no es un pdf")
        (tmp_path / "ok.txt").write_text("Documento válido.", encoding="utf-8")

        sections, files = load_corpus(tmp_path)

        assert files == 1 and sections[0].source == "ok.txt"


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------
class TestChunking:
    def test_short_text_is_single_chunk(self):
        assert chunk_text("texto corto") == ["texto corto"]

    def test_empty_text_returns_no_chunks(self):
        assert chunk_text("   ") == []

    def test_documented_example(self):
        assert chunk_text("uno dos tres cuatro cinco seis", size=20, overlap=5) == [
            "uno dos tres cuatro",
            "cuatro cinco seis",
        ]

    def test_chunks_respect_size_never_split_words_and_cover_all_words(self):
        words = [f"palabra{i}" for i in range(400)]
        text = " ".join(words)

        chunks = chunk_text(text, size=200, overlap=40)

        assert all(len(c) <= 200 for c in chunks)
        assert all(set(c.split()) <= set(words) for c in chunks)  # ninguna palabra partida
        assert set(" ".join(chunks).split()) == set(words)       # nada se pierde

    def test_consecutive_chunks_overlap(self):
        text = " ".join(f"w{i}" for i in range(300))
        chunks = chunk_text(text, size=100, overlap=30)
        assert chunks[0].split()[-1] in chunks[1].split()

    @pytest.mark.parametrize("size, overlap", [(0, 0), (100, 100), (100, -1)])
    def test_invalid_parameters_raise(self, size, overlap):
        with pytest.raises(ValueError):
            chunk_text("texto", size=size, overlap=overlap)

    def test_build_chunks_keeps_mandatory_metadata_and_deterministic_ids(self, tmp_path):
        path = tmp_path / "doc.md"
        path.write_text(MARKDOWN_DOC, encoding="utf-8")
        sections = read_markdown(path, "doc.md")

        first, second = build_chunks(sections), build_chunks(sections)

        assert [c.id for c in first] == [c.id for c in second]
        assert len({c.id for c in first}) == len(first)
        for chunk in first:
            meta = chunk.metadata()
            assert meta["source"] == "doc.md"
            assert meta["page"].startswith("Sección")
            assert len(chunk.text) >= MIN_CHUNK_CHARS

    def test_embedding_text_uses_section_heading_without_prefix(self):
        chunk = Chunk("id", "contenido", "doc.md", "Sección 4: Circuit Breaker", "T", 0, "md")
        assert chunk.embedding_text() == "Circuit Breaker\ncontenido"

    def test_default_chunk_size_constant(self):
        assert CHUNK_SIZE == 800


# ---------------------------------------------------------------------------
# Formato de contexto para el prompt
# ---------------------------------------------------------------------------
class TestFormatContext:
    def test_numbers_chunks_and_includes_citation(self):
        chunks = [RetrievedChunk("Texto A", "a.md", "Sección 1: X", "T", 0.71234)]
        context = format_context(chunks)
        assert context.startswith("[1] Fuente: a.md | Sección 1: X | score 0.71")
        assert "Texto A" in context

    def test_empty_results_message(self):
        assert "No se recuperaron" in format_context([])

    def test_to_trace_rounds_score(self):
        trace = RetrievedChunk("t", "a.md", "Página 2", "T", 0.123456).to_trace()
        assert trace == {"source": "a.md", "page": "Página 2", "score": 0.1235}


# ---------------------------------------------------------------------------
# Integración: modelo real + ChromaDB temporal
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def indexed(tmp_path_factory):
    """Indexa un corpus pequeño de prueba una sola vez para todo el módulo."""
    base = tmp_path_factory.mktemp("rag")
    corpus = base / "corpus"
    corpus.mkdir()
    (corpus / "patrones.md").write_text(MARKDOWN_DOC, encoding="utf-8")
    _write_minimal_pdf(corpus / "slas.pdf", ["El presupuesto de errores es lo que permite el SLO"])
    index = RagIndex(base / "chroma", "test_collection", "all-MiniLM-L6-v2")
    report = index.ingest(corpus)
    return index, report


@pytest.mark.integration
class TestRagIndexIntegration:
    def test_ingest_report_counts(self, indexed):
        index, report = indexed
        assert report.files == 2
        assert report.chunks == index.count() > 0

    def test_search_returns_correct_source_and_section(self, indexed):
        index, _ = indexed
        results = index.search("¿Cuáles son los estados del circuit breaker?", top_k=2)
        assert results[0].source == "patrones.md"
        assert results[0].page == "Sección 1: Circuit Breaker"

    def test_search_cites_pdf_page(self, indexed):
        index, _ = indexed
        results = index.search("presupuesto de errores SLO", top_k=1)
        assert (results[0].source, results[0].page) == ("slas.pdf", "Página 1")

    def test_results_sorted_by_score_and_bounded_by_k(self, indexed):
        index, _ = indexed
        results = index.search("transacciones locales", top_k=3)
        assert len(results) == 3
        assert all(-1.0 <= r.score <= 1.0 for r in results)
        assert [r.score for r in results] == sorted((r.score for r in results), reverse=True)

    def test_k_larger_than_index_returns_all(self, indexed):
        index, _ = indexed
        assert len(index.search("saga", top_k=100)) == index.count()

    def test_empty_query_returns_nothing(self, indexed):
        index, _ = indexed
        assert index.search("   ") == []

    def test_invalid_top_k_raises(self, indexed):
        index, _ = indexed
        with pytest.raises(ValueError):
            index.search("saga", top_k=0)

    def test_reingest_is_idempotent(self, indexed, tmp_path):
        index, report = indexed
        corpus = tmp_path / "c"
        corpus.mkdir()
        (corpus / "patrones.md").write_text(MARKDOWN_DOC, encoding="utf-8")
        _write_minimal_pdf(corpus / "slas.pdf", ["El presupuesto de errores es lo que permite el SLO"])
        index.ingest(corpus)
        assert index.count() == report.chunks


def test_markdown_level3_headings_become_subsections_with_parent_context(tmp_path):
    """Los "###" son unidades citables "Sección N.M: Padre › Hijo"; un "##" vacío solo numera."""
    doc = ("# Doc\n\n## 1. Calidad\n\nIntro de calidad.\n\n### Fiabilidad\n\nMadurez y tolerancia.\n\n"
           "### Seguridad\n\nConfidencialidad.\n\n## Estilos\n\n### Capas\n\nPresentación y negocio.\n")
    path = tmp_path / "doc.md"
    path.write_text(doc, encoding="utf-8")

    pages = [s.page for s in read_markdown(path, "doc.md")]

    assert pages == [
        "Sección 1: Calidad",
        "Sección 1.1: Calidad › Fiabilidad",
        "Sección 1.2: Calidad › Seguridad",
        "Sección 2.1: Estilos › Capas",  # "## Estilos" no tiene cuerpo propio: no genera sección
    ]


def test_embedding_text_strips_subsection_prefix():
    chunk = Chunk("id", "texto", "d.md", "Sección 2.3: ISO 25010 › Fiabilidad", "T", 0, "md")
    assert chunk.embedding_text() == "ISO 25010 › Fiabilidad\ntexto"


class TestCorpusFingerprint:
    def test_changes_when_a_document_is_added_or_edited(self, tmp_path):
        from src.rag import corpus_fingerprint

        (tmp_path / "a.md").write_text("# A\n\n## Uno\n\ntexto", encoding="utf-8")
        first = corpus_fingerprint(tmp_path)
        assert corpus_fingerprint(tmp_path) == first  # determinista
        (tmp_path / "a.md").write_text("# A\n\n## Uno\n\ntexto editado", encoding="utf-8")
        edited = corpus_fingerprint(tmp_path)
        (tmp_path / "b.md").write_text("# B\n\n## Dos\n\nnuevo", encoding="utf-8")
        assert len({first, edited, corpus_fingerprint(tmp_path)}) == 3

    def test_ignores_fuentes_and_unsupported_files(self, tmp_path):
        from src.rag import corpus_fingerprint

        (tmp_path / "a.md").write_text("contenido", encoding="utf-8")
        before = corpus_fingerprint(tmp_path)
        (tmp_path / "FUENTES.md").write_text("bibliografía", encoding="utf-8")
        (tmp_path / "foto.png").write_bytes(b"\x89PNG")
        assert corpus_fingerprint(tmp_path) == before


@pytest.mark.integration
def test_index_detects_stale_corpus_and_reingest_clears_it(tmp_path):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "patrones.md").write_text(MARKDOWN_DOC, encoding="utf-8")
    index = RagIndex(tmp_path / "chroma", "stale_test", "all-MiniLM-L6-v2")

    assert index.is_stale(corpus)              # vacío
    index.ingest(corpus)
    assert not index.is_stale(corpus)          # recién indexado
    (corpus / "nuevo.md").write_text("# Nuevo\n\n## CQRS\n\nSepara comandos y consultas.", encoding="utf-8")
    assert index.is_stale(corpus)              # corpus cambió → hay que re-indexar
    index.ingest(corpus)
    assert not index.is_stale(corpus)


# ---------------------------------------------------------------------------
# PDFs reales del corpus
# ---------------------------------------------------------------------------
CORPUS_DIR = Path(__file__).resolve().parent.parent / "data" / "corpus"
CORPUS_PDFS = sorted(CORPUS_DIR.glob("*.pdf"))


def test_title_from_filename_strips_order_prefix_and_language_suffix():
    from src.rag import _title_from_filename

    assert _title_from_filename(Path("01_cisa_modelo_madurez_confianza_cero_v2_es.pdf")) == \
        "cisa modelo madurez confianza cero v2"
    assert _title_from_filename(Path("guia-ddd.pdf")) == "guia ddd"


def test_pdf_embedding_text_uses_document_title_not_page_label():
    chunk = Chunk("id", "texto de la página", "x.pdf", "Página 9", "cisa modelo madurez", 0, "pdf")
    assert chunk.embedding_text() == "cisa modelo madurez\ntexto de la página"


def test_pdf_title_comes_from_filename(tmp_path):
    path = tmp_path / "03_guia_patrones_es.pdf"
    _write_minimal_pdf(path, ["Contenido de prueba"])
    assert read_pdf(path, path.name)[0].title == "guia patrones"


@pytest.mark.parametrize("pdf", CORPUS_PDFS, ids=[p.name for p in CORPUS_PDFS])
def test_corpus_pdfs_are_readable_and_cited_by_page(pdf):
    sections = read_pdf(pdf, pdf.name)
    assert len(sections) >= 5, "el PDF debe tener texto extraíble (no escaneado)"
    assert all(re.fullmatch(r"Página \d+", s.page) for s in sections)
    assert build_chunks(sections), "el PDF debe producir fragmentos indexables"


def test_format_context_cites_pdf_page():
    context = format_context([RetrievedChunk("texto", "01_cisa.pdf", "Página 10", "cisa", 0.7)])
    assert context.startswith("[1] Fuente: 01_cisa.pdf | Página 10")
