"""
Pruebas de ``src/telegram_format.py`` (funciones puras) y de los comandos de
auditoría de ``src/bot.py`` (/evidencia, /fuentes, /fuente) con Telegram simulado.
"""

import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from src.rag import RetrievedChunk
from src.telegram_format import (
    EVIDENCE_HINT,
    document_caption,
    evidence_messages,
    format_answer_html,
    github_slug,
    github_url,
    list_corpus_files,
    markdown_anchor,
    resolve_corpus_file,
    sources_list_message,
)

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "data" / "corpus"
BASE = "https://github.com/u/r/blob/main/data/corpus"

RAG_ANSWER = (
    "Circuit Breaker:\n"
    "El patrón corta llamadas a una dependencia que falla [Fuente: patrones_sistemas_distribuidos.md, Sección 4: Circuit Breaker (cortocircuito)].\n\n"
    "- Cerrado: pasan las llamadas.\n"
    "- Abierto: falla rápido [Fuente: adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md, Sección 3: Decisión].\n\n"
    "Fuentes: patrones_sistemas_distribuidos.md, adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md"
)


# ---------------------------------------------------------------------------
# Formato HTML seguro
# ---------------------------------------------------------------------------
class TestFormatAnswerHtml:
    def test_citations_become_numbered_markers_and_grouped_sources_block(self):
        html_text = format_answer_html(RAG_ANSWER, "RAG", has_evidence=True)

        assert "[Fuente:" not in html_text
        assert "<i>[1]</i>" in html_text and "<i>[2]</i>" in html_text
        assert "📚 <b>Fuentes consultadas:</b>" in html_text
        assert "• [1] <code>patrones_sistemas_distribuidos.md</code> — Sección 4: Circuit Breaker (cortocircuito)" in html_text
        assert "• [2] <code>adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md</code> — Sección 3: Decisión" in html_text
        assert "\nFuentes:" not in html_text  # la línea cruda la reemplaza el bloque visual

    def test_repeated_citation_reuses_the_same_number(self):
        text = "Uno [Fuente: a.md, Sección 1: X]. Dos [Fuente: a.md, Sección 1: X]."
        html_text = format_answer_html(text, "RAG")
        assert html_text.count("• [1]") == 1 and "[2]" not in html_text

    def test_bullets_and_title_line(self):
        html_text = format_answer_html(RAG_ANSWER, "RAG")
        assert html_text.startswith("<b>Circuit Breaker:</b>")
        assert "• Cerrado: pasan las llamadas." in html_text

    def test_escapes_html_special_characters_from_the_llm(self):
        text = 'Si A < B && C > D usa <script>alert("x")</script> [Fuente: a.md, Sección 1: X <y>]'
        html_text = format_answer_html(text, "RAG")
        assert "<script>" not in html_text
        assert "&lt;script&gt;" in html_text and "A &lt; B &amp;&amp; C &gt; D" in html_text
        assert "Sección 1: X &lt;y&gt;" in html_text

    def test_filenames_are_wrapped_in_code_to_avoid_broken_links(self):
        html_text = format_answer_html("Revisa tacticas.md y el archivo src/calculator.py.", "DIRECTO")
        assert "<code>tacticas.md</code>" in html_text
        assert "<code>src/calculator.py</code>" in html_text

    def test_evidence_hint_only_for_rag_with_evidence(self):
        assert EVIDENCE_HINT in format_answer_html(RAG_ANSWER, "RAG", has_evidence=True)
        assert EVIDENCE_HINT not in format_answer_html(RAG_ANSWER, "RAG", has_evidence=False)
        assert EVIDENCE_HINT not in format_answer_html("Hola", "DIRECTO", has_evidence=True)

    def test_tool_route_cites_calculator(self):
        text = "A = 0.9999.\n\nFuentes: herramienta de cálculo src/calculator.py"
        html_text = format_answer_html(text, "HERRAMIENTA")
        assert "📚 <b>Fuentes consultadas:</b>\n• <code>src/calculator.py</code> — herramienta de cálculo" in html_text

    def test_eval_rubric_still_scores_the_raw_answer(self):
        """La evaluación puntúa el texto crudo del LLM, no el HTML: el formato no le quita puntos."""
        from eval.metrics import score_answer

        chunks = [SimpleNamespace(source="patrones_sistemas_distribuidos.md", page="Sección 4: Circuit Breaker (cortocircuito)"),
                  SimpleNamespace(source="adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md", page="Sección 3: Decisión")]
        result = score_answer(RAG_ANSWER, "RAG", chunks)
        assert result.valid_citations == 2 and result.invalid_citations == 0


# ---------------------------------------------------------------------------
# Enlaces a GitHub con ancla
# ---------------------------------------------------------------------------
class TestGithubLinks:
    @pytest.mark.parametrize("heading, slug", [
        ("4. Tácticas de disponibilidad", "4-tácticas-de-disponibilidad"),
        ("3. Disponibilidad compuesta: serie, paralelo y k-de-n", "3-disponibilidad-compuesta-serie-paralelo-y-k-de-n"),
        ("1. Arquitectura en capas (Layered)", "1-arquitectura-en-capas-layered"),
        ("Principio 1: verificar explícitamente", "principio-1-verificar-explícitamente"),
    ])
    def test_github_slug(self, heading, slug):
        assert github_slug(heading) == slug

    def test_markdown_anchor_for_level2_and_level3_sections(self):
        assert markdown_anchor(CORPUS / "atributos_calidad_y_tacticas.md",
                               "Sección 4: Tácticas de disponibilidad") == "4-tácticas-de-disponibilidad"
        assert markdown_anchor(CORPUS / "seguridad_zerotrust_ia_rag.md",
                               "Sección 1.3: Arquitectura Zero Trust › Principio 1: verificar explícitamente") \
            == "principio-1-verificar-explícitamente"

    def test_markdown_anchor_handles_duplicate_headings(self, tmp_path):
        doc = tmp_path / "d.md"
        doc.write_text("# D\n\n## 1. A\n\n### Ventajas\n\nx\n\n## 2. B\n\n### Ventajas\n\ny\n", encoding="utf-8")
        assert markdown_anchor(doc, "Sección 1.1: A › Ventajas") == "ventajas"
        assert markdown_anchor(doc, "Sección 2.1: B › Ventajas") == "ventajas-1"
        assert markdown_anchor(doc, "Sección 9: No existe") is None

    def test_pdf_link_uses_page_anchor(self):
        url = github_url(BASE, CORPUS, "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf", "Página 10")
        assert url == f"{BASE}/01_cisa_modelo_madurez_confianza_cero_v2_es.pdf#page=10"

    def test_md_link_uses_section_anchor_url_encoded(self):
        url = github_url(BASE, CORPUS, "atributos_calidad_y_tacticas.md", "Sección 4: Tácticas de disponibilidad")
        assert url.startswith(f"{BASE}/atributos_calidad_y_tacticas.md#4-t")
        assert "%C3%A1" in url  # "á" codificada para que el enlace funcione en Telegram


# ---------------------------------------------------------------------------
# /evidencia, /fuentes, /fuente (funciones puras)
# ---------------------------------------------------------------------------
CHUNKS = (
    RetrievedChunk("Texto literal con <etiquetas> & símbolos.", "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf",
                   "Página 10", "cisa", 0.71),
    RetrievedChunk("El circuit breaker tiene tres estados.", "patrones_sistemas_distribuidos.md",
                   "Sección 4: Circuit Breaker (cortocircuito)", "T", 0.66),
)


class TestEvidenceAndSources:
    def test_evidence_messages_show_literal_text_page_score_and_link(self):
        messages = evidence_messages("¿Pilares de CISA?", CHUNKS, BASE, CORPUS)
        assert len(messages) == 3  # cabecera + un mensaje por fragmento
        assert "¿Pilares de CISA?" in messages[0]
        first = messages[1]
        assert "<blockquote>Texto literal con &lt;etiquetas&gt; &amp; símbolos.</blockquote>" in first
        assert "📍 Página 10 · similitud 0.71" in first
        assert "#page=10" in first
        assert all(len(m) < 4096 for m in messages)

    def test_list_corpus_files_includes_pdfs_first_and_subfolders(self):
        files = [p.as_posix() for p in list_corpus_files(CORPUS)]
        assert files[0].endswith(".pdf")
        assert "adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md" in files

    def test_sources_list_message(self):
        message = sources_list_message(CORPUS)
        assert "<code>01_cisa_modelo_madurez_confianza_cero_v2_es.pdf</code>" in message
        assert "/fuente &lt;archivo&gt;" in message

    def test_document_caption_lists_recovered_pages(self):
        caption = document_caption("01_cisa_modelo_madurez_confianza_cero_v2_es.pdf", CHUNKS)
        assert "Recuperado en la última consulta: Página 10" in caption


class TestPathTraversalProtection:
    @pytest.mark.parametrize("name", [
        "tradeoffs_y_atam.md",
        "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf",
        "adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md",
        "ADR-D02-saga-orquestada-flujo-pedido.md",          # solo el nombre, resuelto en subcarpeta
        "  'tradeoffs_y_atam.md'  ",                          # comillas y espacios
    ])
    def test_valid_corpus_files_resolve_inside_corpus(self, name):
        path = resolve_corpus_file(CORPUS, name)
        assert path is not None and path.is_relative_to(CORPUS.resolve())

    @pytest.mark.parametrize("name", [
        "../.env", "../../.env", "..\\..\\.env", "../src/config.py", "/etc/passwd",
        "C:\\Windows\\win.ini", "adr_dominio/../../.env", "../data/corpus/../../README.md",
        "", "   ", "no_existe.md", "foto.png", "x" * 300, "tradeoffs_y_atam.md\x00.pdf",
    ])
    def test_rejects_traversal_absolute_unknown_and_disallowed(self, name):
        assert resolve_corpus_file(CORPUS, name) is None

    def test_rejects_disallowed_extension_inside_corpus(self, tmp_path):
        (tmp_path / "secreto.env").write_text("KEY=1", encoding="utf-8")
        (tmp_path / "ok.md").write_text("# ok", encoding="utf-8")
        assert resolve_corpus_file(tmp_path, "secreto.env") is None
        assert resolve_corpus_file(tmp_path, "ok.md") == (tmp_path / "ok.md").resolve()

    def test_rejects_symlink_escaping_corpus(self, tmp_path):
        outside = tmp_path / "fuera.md"
        outside.write_text("secreto", encoding="utf-8")
        corpus = tmp_path / "corpus"
        corpus.mkdir()
        try:
            (corpus / "enlace.md").symlink_to(outside)
        except (OSError, NotImplementedError):
            pytest.skip("El sistema no permite crear enlaces simbólicos")
        assert resolve_corpus_file(corpus, "enlace.md") is None


# ---------------------------------------------------------------------------
# Handlers del bot con Telegram simulado
# ---------------------------------------------------------------------------
def _message(text="¿Qué es CQRS?", chat_id=7):
    return SimpleNamespace(text=text, chat_id=chat_id, reply_text=AsyncMock(), reply_document=AsyncMock())


def _update(message, user_id=99):
    return SimpleNamespace(effective_message=message, effective_user=SimpleNamespace(id=user_id))


def _context(agent=None, args=None):
    from src.bot import EvidenceStore, RateLimiter

    application = SimpleNamespace(bot_data={"agent": agent, "rate_limiter": RateLimiter(10, 60),
                                            "evidence": EvidenceStore()})
    return SimpleNamespace(application=application, args=args or [],
                           bot=SimpleNamespace(send_chat_action=AsyncMock()))


def _rich_agent(text=RAG_ANSWER, route="RAG", chunks=CHUNKS):
    from unittest.mock import MagicMock

    agent = MagicMock()
    trace = SimpleNamespace(category="patron", route_taken=route, latency_seconds=0.4)
    agent.answer.return_value = SimpleNamespace(text=text, trace=trace, chunks=chunks)
    return agent


class TestBotAuditCommands:
    def test_rag_answer_is_sent_as_html_and_evidence_is_stored(self):
        from telegram.constants import ParseMode

        from src.bot import handle_message

        message, context = _message(), _context(_rich_agent())
        asyncio.run(handle_message(_update(message), context))

        sent, kwargs = message.reply_text.await_args
        assert kwargs["parse_mode"] == ParseMode.HTML
        assert "📚 <b>Fuentes consultadas:</b>" in sent[0] and EVIDENCE_HINT in sent[0]
        evidence = context.application.bot_data["evidence"].get(7)
        assert evidence.query == "¿Qué es CQRS?" and evidence.chunks == CHUNKS

    def test_html_rejected_by_telegram_falls_back_to_plain_text(self):
        from telegram.error import BadRequest

        from src.bot import handle_message

        message, context = _message(), _context(_rich_agent())
        message.reply_text.side_effect = [BadRequest("Can't parse entities"), None]
        asyncio.run(handle_message(_update(message), context))

        assert message.reply_text.await_count == 2
        plain = message.reply_text.await_args_list[1].args[0]
        assert "<b>" not in plain and "Fuentes consultadas" in plain

    def test_evidencia_sends_literal_fragments_of_last_query(self):
        from src.bot import evidence_command, handle_message

        message, context = _message(), _context(_rich_agent())
        asyncio.run(handle_message(_update(message), context))
        message.reply_text.reset_mock()

        asyncio.run(evidence_command(_update(message), context))

        texts = [c.args[0] for c in message.reply_text.await_args_list]
        assert len(texts) == 3
        assert "El circuit breaker tiene tres estados." in texts[2]

    def test_evidencia_without_previous_query(self):
        from src.bot import NO_EVIDENCE_MESSAGE, evidence_command

        message = _message()
        asyncio.run(evidence_command(_update(message), _context()))
        message.reply_text.assert_awaited_once_with(NO_EVIDENCE_MESSAGE)

    def test_evidencia_after_non_rag_answer(self):
        from src.bot import NO_RAG_EVIDENCE_MESSAGE, evidence_command, handle_message

        message, context = _message("2 servidores de 99 % en paralelo"), _context(
            _rich_agent("A = 0.9999.\n\nFuentes: herramienta de cálculo src/calculator.py", "HERRAMIENTA", ()))
        asyncio.run(handle_message(_update(message), context))
        message.reply_text.reset_mock()
        asyncio.run(evidence_command(_update(message), context))
        message.reply_text.assert_awaited_once_with(NO_RAG_EVIDENCE_MESSAGE)

    def test_fuentes_lists_corpus(self):
        from src.bot import sources_command

        message = _message("/fuentes")
        asyncio.run(sources_command(_update(message), _context()))
        assert "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf" in message.reply_text.await_args.args[0]

    def test_fuente_sends_real_file_with_recovered_page_in_caption(self):
        from src.bot import handle_message, source_command

        message, context = _message(), _context(_rich_agent())
        asyncio.run(handle_message(_update(message), context))
        context.args = ["01_cisa_modelo_madurez_confianza_cero_v2_es.pdf"]

        asyncio.run(source_command(_update(message), context))

        kwargs = message.reply_document.await_args.kwargs
        assert kwargs["filename"] == "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf"
        assert "Página 10" in kwargs["caption"]

    def test_fuente_without_argument_sends_top_document_of_last_query(self):
        from src.bot import handle_message, source_command

        message, context = _message(), _context(_rich_agent())
        asyncio.run(handle_message(_update(message), context))
        asyncio.run(source_command(_update(message), context))
        assert message.reply_document.await_args.kwargs["filename"] == CHUNKS[0].source

    @pytest.mark.parametrize("args", [["../.env"], ["..", "..", ".env"], ["../src/config.py"], ["/etc/passwd"]])
    def test_fuente_blocks_path_traversal(self, args):
        from src.bot import FUENTE_NOT_FOUND_MESSAGE, source_command

        message, context = _message(), _context(args=args)
        asyncio.run(source_command(_update(message), context))
        message.reply_document.assert_not_awaited()
        message.reply_text.assert_awaited_once_with(FUENTE_NOT_FOUND_MESSAGE)

    def test_evidence_store_is_bounded(self):
        from src.bot import Evidence, EvidenceStore

        store = EvidenceStore(max_chats=2)
        for chat in (1, 2, 3):
            store.save(chat, Evidence("q", "RAG", ()))
        assert len(store) == 2 and store.get(1) is None and store.get(3) is not None
