"""
Módulo ``telegram_format`` — Presentación de respuestas y auditoría de fuentes en Telegram.

Funciones PURAS (sin Telegram ni red), por eso se prueban de forma aislada:

    - ``format_answer_html``: convierte el texto del LLM en HTML seguro de Telegram:
        · escapa ``& < >`` (html.escape) antes de insertar cualquier etiqueta propia;
        · reemplaza cada cita ``[Fuente: archivo, sección]`` por un marcador ``[n]`` y
          agrupa las fuentes en un bloque final "📚 Fuentes consultadas";
        · viñetas "- " → "• ", líneas-título terminadas en ":" → <b>negrita</b>;
        · nombres de archivo (.md, .pdf, .py…) dentro de <code> para que Telegram no
          los convierta en enlaces web rotos (``tacticas.md`` → ``https://tacticas.md``).
    - ``evidence_messages``: mensajes de /evidencia con el texto literal de cada fragmento.
    - ``github_url`` / ``markdown_anchor``: enlace directo a GitHub en la sección (#ancla)
      o en la página (#page=N) exacta.
    - ``resolve_corpus_file``: resuelve el archivo pedido en /fuente SOLO dentro del corpus
      (protección contra path traversal).

Por qué el LLM sigue escribiendo ``[Fuente: ...]``:
    La evaluación (eval/metrics.py) puntúa el texto CRUDO del generador: las citas
    válidas e inventadas se detectan con ese patrón. El formato visual se aplica después,
    solo al enviar a Telegram, así que la evaluación no pierde puntuación.
"""

import html
import re
from pathlib import Path
from typing import Iterable, Sequence
from urllib.parse import quote

# Mismo patrón de cita que eval/metrics.py (no se importa: src no depende de eval).
CITATION_RE = re.compile(r"\[Fuente:\s*([^,\]]+?)\s*,\s*([^\]]+?)\s*\]")
_FUENTES_LINE_RE = re.compile(r"^\s*Fuentes\s*:.*$", re.IGNORECASE | re.MULTILINE)
# Nombres de archivo que Telegram tomaría como dominios web (".md" es el TLD de Moldavia).
_FILENAME_RE = re.compile(r"(?<![\w/<>])((?:[\w\-]+/)*[\w\-.]+\.(?:md|pdf|py|txt|json|jsonl))\b")
_BULLET_RE = re.compile(r"^\s*[-*]\s+")
_PLACEHOLDER = "\x00{}\x00"
_PLACEHOLDER_RE = re.compile(r"\s?\x00(\d+)\x00")

ROUTE_RAG = "RAG"
ROUTE_TOOL = "HERRAMIENTA"
EVIDENCE_HINT = ("💡 <i>Usa /evidencia para ver el fragmento literal o "
                 "/fuente &lt;archivo&gt; para descargar el documento.</i>")
ALLOWED_SUFFIXES = (".md", ".pdf", ".txt")
TOOL_SOURCE_LINE = "• <code>src/calculator.py</code> — herramienta de cálculo"
MAX_TITLE_CHARS = 80


# ---------------------------------------------------------------------------
# Respuesta del agente → HTML de Telegram
# ---------------------------------------------------------------------------
def _wrap_filenames(escaped: str) -> str:
    """Envuelve nombres de archivo en <code> (el texto ya está escapado)."""
    return _FILENAME_RE.sub(r"<code>\1</code>", escaped)


def _format_line(line: str) -> str:
    """Viñetas "- " → "• " y líneas-título ("Algo:") → negrita."""
    if _BULLET_RE.match(line):
        return "• " + _BULLET_RE.sub("", line)
    stripped = line.strip()
    if stripped.endswith(":") and 0 < len(stripped) <= MAX_TITLE_CHARS and "\x00" not in stripped:
        return f"<b>{stripped}</b>"
    return line


def format_answer_html(text: str, route: str, has_evidence: bool = False) -> str:
    """
    Convierte la respuesta del generador en HTML seguro para ``parse_mode="HTML"``.

    Args:
        text: Respuesta cruda del LLM (con citas ``[Fuente: archivo, sección]``).
        route: Ruta tomada ("RAG", "HERRAMIENTA" o "DIRECTO").
        has_evidence: Si hay fragmentos guardados para /evidencia (añade la pista final).

    Returns:
        HTML con marcadores [n], bloque "📚 Fuentes consultadas" y, en RAG, la pista
        de los comandos de auditoría.
    """
    sources: list[tuple[str, str]] = []

    def to_placeholder(match: re.Match) -> str:
        key = (match.group(1).strip(), match.group(2).strip())
        if key not in sources:
            sources.append(key)
        return _PLACEHOLDER.format(sources.index(key) + 1)

    body = CITATION_RE.sub(to_placeholder, text or "")
    body = _FUENTES_LINE_RE.sub("", body).strip()  # la reemplaza el bloque visual
    body = _wrap_filenames(html.escape(body, quote=False))
    lines = [_format_line(line) for line in body.splitlines()]
    body = "\n".join(lines)
    body = _PLACEHOLDER_RE.sub(lambda m: f" <i>[{m.group(1)}]</i>", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()

    blocks = [body]
    if sources:
        items = [f"• [{n}] <code>{html.escape(src, quote=False)}</code> — {html.escape(page, quote=False)}"
                 for n, (src, page) in enumerate(sources, start=1)]
        blocks.append("📚 <b>Fuentes consultadas:</b>\n" + "\n".join(items))
    elif route == ROUTE_TOOL:
        blocks.append("📚 <b>Fuentes consultadas:</b>\n" + TOOL_SOURCE_LINE)
    if route == ROUTE_RAG and has_evidence:
        blocks.append(EVIDENCE_HINT)
    return "\n\n".join(b for b in blocks if b)


# ---------------------------------------------------------------------------
# Enlaces directos a GitHub (sección o página exacta)
# ---------------------------------------------------------------------------
_ANY_HEADING_RE = re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.+?)\s*$")
_LEADING_NUMBER = re.compile(r"^\d+[\.\)\-]?\s*")


def github_slug(heading: str) -> str:
    """
    Algoritmo de anclas de GitHub: minúsculas, se eliminan los signos de puntuación
    (se conservan letras con tilde, dígitos, "-" y "_") y los espacios pasan a "-".
    "4. Tácticas de disponibilidad" → "4-tácticas-de-disponibilidad".
    """
    slug = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return slug.replace(" ", "-")


def markdown_anchor(md_path: Path, page_label: str) -> str | None:
    """
    Devuelve el ancla de GitHub del encabezado cuyo rótulo RAG es ``page_label``.

    Replica la numeración de ``src.rag.read_markdown`` ("Sección N" para "##",
    "Sección N.M: Padre › Hijo" para "###") y el contador de anclas duplicadas de
    GitHub ("-1", "-2"...). Devuelve None si no encuentra el encabezado.
    """
    try:
        lines = md_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    seen: dict[str, int] = {}
    major = minor = 0
    parent = ""
    for line in lines:
        match = _ANY_HEADING_RE.match(line)
        if not match:
            continue
        raw = match.group("title")
        slug = github_slug(raw)
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchor = slug if count == 0 else f"{slug}-{count}"
        heading = _LEADING_NUMBER.sub("", raw).strip()
        level = len(match.group("level"))
        if level == 2:
            major, minor, parent = major + 1, 0, heading
            label = f"Sección {major}: {heading}"
        elif level == 3:
            minor += 1
            label = f"Sección {major}.{minor}: {parent} › {heading}" if parent else f"Sección {major}.{minor}: {heading}"
        else:
            continue
        if label == page_label:
            return anchor
    return None


def github_url(base_url: str, corpus_root: Path, source: str, page: str) -> str:
    """
    Enlace directo al punto exacto del documento en GitHub.

    - PDF  "Página 10"            → .../archivo.pdf#page=10
    - MD   "Sección 4: Tácticas…" → .../archivo.md#4-tácticas-de-disponibilidad
    """
    url = f"{base_url.rstrip('/')}/{quote(source)}"
    page_match = re.fullmatch(r"Página (\d+)", page.strip())
    if page_match:
        return f"{url}#page={page_match.group(1)}"
    if source.lower().endswith(".md"):
        anchor = markdown_anchor(corpus_root / source, page)
        if anchor:
            return f"{url}#{quote(anchor)}"
    return url


# ---------------------------------------------------------------------------
# /evidencia
# ---------------------------------------------------------------------------
def evidence_messages(query: str, chunks: Sequence, base_url: str, corpus_root: Path) -> list[str]:
    """
    Un mensaje HTML por fragmento recuperado, con su texto LITERAL, documento,
    sección/página, score y enlace a GitHub. Un fragmento ocupa hasta ~800
    caracteres, así que cada mensaje queda muy por debajo del límite de 4096.
    """
    total = len(chunks)
    messages = [f"🔎 <b>Evidencia de la última consulta</b>\n<i>{html.escape(query, quote=False)}</i>\n"
                f"Fragmentos literales recuperados por el RAG: {total}"]
    for number, chunk in enumerate(chunks, start=1):
        url = github_url(base_url, corpus_root, chunk.source, chunk.page)
        messages.append(
            f"<b>[{number}/{total}]</b> 📄 <code>{html.escape(chunk.source, quote=False)}</code>\n"
            f"📍 {html.escape(chunk.page, quote=False)} · similitud {chunk.score:.2f}\n"
            f"<blockquote>{html.escape(chunk.text, quote=False)}</blockquote>\n"
            f'🔗 <a href="{html.escape(url)}">Abrir en GitHub en este punto</a>'
        )
    return messages


# ---------------------------------------------------------------------------
# /fuentes y /fuente
# ---------------------------------------------------------------------------
def list_corpus_files(corpus_root: Path) -> list[Path]:
    """Archivos descargables del corpus (rutas relativas), PDFs primero."""
    root = corpus_root.resolve()
    files = [p.relative_to(root) for p in root.rglob("*")
             if p.is_file() and p.suffix.lower() in ALLOWED_SUFFIXES]
    return sorted(files, key=lambda p: (p.suffix.lower() != ".pdf", p.as_posix().lower()))


def sources_list_message(corpus_root: Path) -> str:
    """Mensaje HTML de /fuentes con todos los archivos disponibles y su tamaño."""
    root = corpus_root.resolve()
    lines = ["📚 <b>Documentos del corpus</b>"]
    for rel in list_corpus_files(root):
        size_kb = (root / rel).stat().st_size / 1024
        lines.append(f"• <code>{html.escape(rel.as_posix(), quote=False)}</code> ({size_kb:,.0f} KB)")
    lines.append("\nDescarga uno con <code>/fuente &lt;archivo&gt;</code>, por ejemplo "
                 "<code>/fuente 01_cisa_modelo_madurez_confianza_cero_v2_es.pdf</code>.")
    return "\n".join(lines)


def resolve_corpus_file(corpus_root: Path, requested: str) -> Path | None:
    """
    Resuelve el archivo pedido en /fuente SOLO dentro del corpus.

    Protección contra path traversal: la ruta se normaliza con ``resolve()`` (que
    también sigue enlaces simbólicos) y se rechaza si no queda dentro de la carpeta
    del corpus. Se aceptan rutas relativas ("adr_dominio/ADR-D01….md") o solo el
    nombre del archivo (si es único). Solo extensiones .md, .pdf y .txt.

    Returns:
        Ruta absoluta del archivo, o None si no existe, no está permitido o es ambiguo.
    """
    name = (requested or "").strip().strip("\"'`")
    if not name or "\x00" in name or len(name) > 255:
        return None
    root = corpus_root.resolve()

    def allowed(path: Path) -> bool:
        return path.is_file() and path.is_relative_to(root) and path.suffix.lower() in ALLOWED_SUFFIXES

    try:
        candidate = (root / name).resolve()
    except (OSError, ValueError):
        return None
    if allowed(candidate):
        return candidate
    if "/" in name or "\\" in name:  # Una ruta explícita que no resolvió dentro del corpus.
        return None
    matches = [p.resolve() for p in root.rglob("*") if p.name == name]
    matches = [p for p in matches if allowed(p)]
    return matches[0] if len(matches) == 1 else None


def document_caption(relative_name: str, chunks: Iterable) -> str:
    """Pie de /fuente: el documento y las secciones/páginas que se recuperaron de él."""
    pages = []
    for chunk in chunks:
        if (chunk.source == relative_name or Path(chunk.source).name == Path(relative_name).name) \
                and chunk.page not in pages:
            pages.append(chunk.page)
    caption = f"📄 <code>{html.escape(relative_name, quote=False)}</code>"
    if pages:
        caption += "\n📍 Recuperado en la última consulta: " + "; ".join(html.escape(p, quote=False) for p in pages)
    return caption[:1000]  # Telegram limita el caption a 1024 caracteres.
