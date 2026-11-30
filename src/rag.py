"""
Módulo ``rag`` — Recuperación Aumentada por Generación (RAG) verificable.

Propósito:
    Convertir el corpus documental (``data/corpus/``) en una base vectorial
    ChromaDB y recuperar los ``top_k`` fragmentos más parecidos a una pregunta,
    SIEMPRE con su documento de origen (``source``) y página/sección (``page``),
    para que el generador pueda citar exactamente de dónde sale cada afirmación.

Flujo de ingesta (``python -m src.rag ingest``):
    1. Lectura   : PDF → una ``Section`` por página (pypdf).
                   Markdown → una ``Section`` por encabezado ``## `` (sección).
                   TXT → una única ``Section``.
    2. Chunking  : cada sección se divide en fragmentos de ~800 caracteres con
                   solapamiento de 150, cortando en espacios (nunca a mitad de palabra).
                   El chunking ocurre DENTRO de cada página/sección, por eso cada
                   fragmento conserva una página/sección exacta.
    3. Embeddings: modelo local ``all-MiniLM-L6-v2`` (384 dimensiones, CPU).
    4. Indexación: ChromaDB persistente con distancia coseno.

Flujo de búsqueda (``RagIndex.search``):
    pregunta → embedding → vecinos más cercanos en ChromaDB → ``RetrievedChunk``
    con texto, fuente, página y ``score`` (similitud coseno = 1 − distancia).

Decisiones de diseño:
    - Los embeddings se calculan con sentence-transformers y se ENTREGAN a Chroma
      (no se usa la función de embeddings interna de Chroma). Así se controla y
      se puede explicar exactamente qué modelo genera los vectores.
    - Al vector de cada fragmento se le antepone el encabezado de su sección
      (texto enriquecido). Mejora la recuperación sin alterar el texto que se
      muestra y se cita.
    - IDs deterministas (hash de fuente + página + índice): re-ingestar el mismo
      corpus produce los mismos IDs.
    - El modelo de embeddings se carga de forma perezosa (solo cuando se usa).
"""

import argparse
import hashlib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

logger = logging.getLogger(__name__)

# chromadb 0.5.23 registra errores espurios de su telemetría (posthog) aunque esté
# desactivada; no afectan a la búsqueda, así que se silencian para no ensuciar los logs.
logging.getLogger("chromadb.telemetry.product.posthog").setLevel(logging.CRITICAL)

# ---------------------------------------------------------------------------
# Constantes de la estrategia de chunking e indexación (ver ADR-002)
# ---------------------------------------------------------------------------
CHUNK_SIZE = 800          # Caracteres por fragmento (~170 palabras < 256 tokens de MiniLM).
CHUNK_OVERLAP = 150       # Solapamiento para no partir una idea entre dos fragmentos.
MIN_CHUNK_CHARS = 40      # Fragmentos más cortos (ruido) se descartan.
EMBED_BATCH_SIZE = 64     # Tamaño de lote al calcular embeddings.
SUPPORTED_EXTENSIONS = {".pdf", ".md", ".txt"}
EXCLUDED_FILES = {"FUENTES.md"}  # Bibliografía: se documenta, no se indexa.
FINGERPRINT_FILE = "corpus_fingerprint.txt"  # Huella del corpus indexado (junto a ChromaDB).

# Encabezados de sección Markdown de nivel 2 y 3: "## 3. Tácticas" / "### Heartbeat".
# (El nivel 1 "# " es el título del documento; "####" o más quedan dentro del cuerpo.)
_SECTION_HEADING = re.compile(r"^(?P<level>#{2,3})\s+(?P<title>.+?)\s*$", re.MULTILINE)
# Numeración inicial opcional del encabezado: "3. ", "3) ", "3 - "
_LEADING_NUMBER = re.compile(r"^\d+[\.\)\-]?\s*")
# Prefijo de la etiqueta de sección: "Sección 4: " o "Sección 4.2: "
_SECTION_PREFIX = re.compile(r"^Sección \d+(?:\.\d+)?:\s*")
# Líneas de cita Markdown ("> Fuente base: ..."): notas de procedencia, no contenido.
_BLOCKQUOTE_LINE = re.compile(r"^>.*$", re.MULTILINE)


# ---------------------------------------------------------------------------
# Estructuras de datos inmutables
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Section:
    """
    Unidad mínima citable del corpus: una página de un PDF o una sección de un .md.

    Atributos:
        source: Ruta relativa del archivo dentro del corpus (ej. "adr_dominio/ADR-D01.md").
        page: Página ("Página 3") o sección ("Sección 4: Tácticas de disponibilidad").
        title: Título del documento (primer "# " del Markdown o nombre del archivo).
        text: Texto plano de la página/sección.
        doc_type: "pdf", "md" o "txt".
    """

    source: str
    page: str
    title: str
    text: str
    doc_type: str


@dataclass(frozen=True)
class Chunk:
    """Fragmento listo para indexar: texto + metadatos obligatorios (source, page)."""

    id: str
    text: str
    source: str
    page: str
    title: str
    chunk_index: int
    doc_type: str

    def metadata(self) -> dict[str, Any]:
        """Metadatos que se guardan en ChromaDB junto al vector."""
        return {
            "source": self.source,
            "page": self.page,
            "title": self.title,
            "chunk_index": self.chunk_index,
            "doc_type": self.doc_type,
        }

    def embedding_text(self) -> str:
        """
        Texto enriquecido que se vectoriza: encabezado de la sección + contenido.

        Se usa solo el encabezado (sin "Sección N:" ni el título del documento)
        porque el título se repite en todas las secciones de un archivo y las
        volvía indistinguibles entre sí (medido: MRR 0.786 → 0.821).
        """
        if self.doc_type == "pdf":
            # Una página de PDF no tiene encabezado semántico ("Página 9" no aporta
            # nada): se antepone el título del documento (tomado del nombre del
            # archivo) para anclar el fragmento a su tema y que no compita con
            # preguntas de otros temas (se observó una página del PDF de CISA
            # como primer resultado de una pregunta sobre MVC).
            return f"{self.title}\n{self.text}"
        heading = _SECTION_PREFIX.sub("", self.page)
        return f"{heading}\n{self.text}"


@dataclass(frozen=True)
class RetrievedChunk:
    """Resultado de una búsqueda: fragmento, procedencia y similitud coseno."""

    text: str
    source: str
    page: str
    title: str
    score: float

    def to_trace(self) -> dict[str, Any]:
        """Formato compacto para el campo ``rag_sources`` de logs/traces.jsonl."""
        return {"source": self.source, "page": self.page, "score": round(self.score, 4)}


@dataclass(frozen=True)
class IngestReport:
    """Resumen de una ingesta: cuántos archivos, secciones y fragmentos se indexaron."""

    files: int
    sections: int
    chunks: int


# ---------------------------------------------------------------------------
# Etapa 1: lectura de documentos
# ---------------------------------------------------------------------------
def read_pdf(path: Path, source: str) -> list[Section]:
    """
    Lee un PDF y devuelve una ``Section`` por cada página con texto.

    Args:
        path: Ruta del archivo PDF.
        source: Nombre relativo que se guardará como metadato ``source``.

    Returns:
        Lista de secciones (páginas vacías o escaneadas sin texto se omiten).
    """
    from pypdf import PdfReader  # Import local: solo se carga si hay PDFs.

    reader = PdfReader(str(path))
    # El título se toma del NOMBRE DEL ARCHIVO (que se elige descriptivo, p. ej.
    # "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf") y no de los metadatos del
    # PDF, que suelen ser basura ("cisa", el nombre de la revista, "Microsoft Word").
    title = _title_from_filename(path)
    sections = []
    # enumerate(..., start=1): las páginas se citan desde 1, como en el documento impreso.
    for page_number, page in enumerate(reader.pages, start=1):
        text = _normalize_whitespace(page.extract_text() or "")
        if text:
            sections.append(Section(source, f"Página {page_number}", title, text, "pdf"))
    return sections


def read_markdown(path: Path, source: str) -> list[Section]:
    """
    Lee un Markdown y lo divide en una ``Section`` por cada encabezado ``##`` o ``###``.

    Numeración y etiquetas (la etiqueta es la cita exacta que verá el usuario):
        ## Calidad                 → "Sección 2: Calidad"
        ### Fiabilidad             → "Sección 2.1: Calidad › Fiabilidad"
    El ``###`` lleva el nombre de su ``##`` padre para que el fragmento conserve el
    contexto semántico (también entra en el texto vectorizado). Un ``##`` cuyo cuerpo
    está vacío (va directo a sus ``###``) no genera sección, pero sí numera.

    El texto anterior al primer ``## `` se guarda como "Sección 0: Introducción"
    si tiene contenido, descartando la línea del título y las citas ``> ...``
    (notas de procedencia, que ya están en FUENTES.md y solo añadían ruido).

    Args:
        path: Ruta del archivo .md.
        source: Nombre relativo que se guardará como metadato ``source``.

    Returns:
        Lista de secciones en el orden en que aparecen en el documento.
    """
    raw = path.read_text(encoding="utf-8")
    title = _markdown_title(raw) or path.stem
    headings = list(_SECTION_HEADING.finditer(raw))

    sections = []
    preamble = _strip_title_line(raw[: headings[0].start()] if headings else raw)
    preamble = _BLOCKQUOTE_LINE.sub("", preamble)
    if _normalize_whitespace(preamble):
        sections.append(
            Section(source, "Sección 0: Introducción", title, _normalize_whitespace(preamble), "md")
        )

    major, minor, parent = 0, 0, ""
    for index, match in enumerate(headings):
        heading = _LEADING_NUMBER.sub("", match.group("title")).strip()
        if match.group("level") == "##":
            major, minor, parent = major + 1, 0, heading
            label = f"Sección {major}: {heading}"
        else:  # "###": subsección del último "##"
            minor += 1
            label = f"Sección {major}.{minor}: {parent} › {heading}" if parent else f"Sección {major}.{minor}: {heading}"
        # El cuerpo va desde el fin de este encabezado hasta el siguiente (de cualquier nivel).
        end = headings[index + 1].start() if index + 1 < len(headings) else len(raw)
        body = _normalize_whitespace(raw[match.end():end])
        if body:
            sections.append(Section(source, label, title, body, "md"))
    return sections


def read_text(path: Path, source: str) -> list[Section]:
    """Lee un .txt completo como una única sección ("Sección 1")."""
    text = _normalize_whitespace(path.read_text(encoding="utf-8"))
    return [Section(source, "Sección 1", path.stem, text, "txt")] if text else []


def load_corpus(corpus_path: Path) -> tuple[list[Section], int]:
    """
    Recorre recursivamente el corpus y lee cada archivo soportado.

    Args:
        corpus_path: Carpeta raíz del corpus.

    Returns:
        Tupla (secciones leídas, número de archivos procesados).

    Raises:
        FileNotFoundError: Si la carpeta del corpus no existe.
    """
    if not corpus_path.is_dir():
        raise FileNotFoundError(f"No existe la carpeta del corpus: {corpus_path}")

    sections: list[Section] = []
    files = 0
    for path in sorted(corpus_path.rglob("*")):  # sorted: orden reproducible.
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if path.name in EXCLUDED_FILES:
            continue
        source = path.relative_to(corpus_path).as_posix()
        suffix = path.suffix.lower()
        try:
            if suffix == ".pdf":
                sections.extend(read_pdf(path, source))
            elif suffix == ".md":
                sections.extend(read_markdown(path, source))
            else:
                sections.extend(read_text(path, source))
            files += 1
        except Exception:  # noqa: BLE001 — un archivo dañado no debe abortar la ingesta.
            logger.exception("No se pudo leer %s; se omite.", source)
    return sections, files


# ---------------------------------------------------------------------------
# Etapa 2: chunking
# ---------------------------------------------------------------------------
def chunk_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Divide un texto en ventanas de ~``size`` caracteres con ``overlap`` de solapamiento,
    cortando siempre en un espacio para no partir palabras.

    Ejemplo (size=20, overlap=5): "uno dos tres cuatro cinco seis" →
        ["uno dos tres cuatro", "cuatro cinco seis"]

    Args:
        text: Texto ya normalizado.
        size: Tamaño máximo aproximado de cada fragmento.
        overlap: Caracteres que se repiten entre fragmentos consecutivos.

    Returns:
        Lista de fragmentos (vacía si el texto está vacío).

    Raises:
        ValueError: Si ``size`` <= 0 o ``overlap`` no está en [0, size).
    """
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError(f"Parámetros inválidos: size={size}, overlap={overlap}.")
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # Retrocede hasta el último espacio para no cortar una palabra.
            last_space = text.rfind(" ", start, end)
            if last_space > start:
                end = last_space
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        # El siguiente fragmento arranca "overlap" caracteres antes del corte; si ese
        # punto cae a mitad de palabra, retrocede al inicio de esa palabra para que
        # el solapamiento nunca se pierda. (start + 1 garantiza que siempre avanza.)
        next_start = max(end - overlap, start + 1)
        space = text.rfind(" ", start + 1, next_start + 1)
        start = space + 1 if space != -1 else next_start
    return [c for c in chunks if c]


def build_chunks(sections: Iterable[Section]) -> list[Chunk]:
    """
    Convierte secciones en fragmentos con ID determinista y metadatos completos.

    Returns:
        Lista de ``Chunk`` (se descartan fragmentos de menos de MIN_CHUNK_CHARS).
    """
    chunks = []
    for section in sections:
        pieces = [p for p in chunk_text(section.text) if len(p) >= MIN_CHUNK_CHARS]
        for index, piece in enumerate(pieces):
            chunks.append(
                Chunk(
                    id=_chunk_id(section.source, section.page, index),
                    text=piece,
                    source=section.source,
                    page=section.page,
                    title=section.title,
                    chunk_index=index,
                    doc_type=section.doc_type,
                )
            )
    return chunks


# ---------------------------------------------------------------------------
# Etapas 3 y 4: embeddings + índice vectorial ChromaDB
# ---------------------------------------------------------------------------
class RagIndex:
    """
    Fachada sobre ChromaDB + sentence-transformers.

    Uso:
        index = RagIndex.from_settings()
        index.ingest(Path("data/corpus"))
        resultados = index.search("¿Qué es un punto de sensibilidad?", top_k=4)
    """

    def __init__(self, chroma_path: Path, collection_name: str, model_name: str) -> None:
        """
        Args:
            chroma_path: Carpeta persistente de ChromaDB.
            collection_name: Nombre de la colección vectorial.
            model_name: Modelo de sentence-transformers (all-MiniLM-L6-v2).
        """
        import chromadb
        from chromadb.config import Settings as ChromaSettings

        chroma_path.mkdir(parents=True, exist_ok=True)
        self._fingerprint_path = chroma_path / FINGERPRINT_FILE
        self._client = chromadb.PersistentClient(
            path=str(chroma_path),
            settings=ChromaSettings(anonymized_telemetry=False),  # Sin telemetría externa.
        )
        self._collection_name = collection_name
        self._model_name = model_name
        self._model = None  # Carga perezosa: ver _embed().
        self._collection = self._get_collection()

    @classmethod
    def from_settings(cls) -> "RagIndex":
        """Crea el índice con la configuración del archivo .env (src/config.py)."""
        from src.config import settings

        return cls(settings.chroma_path, settings.chroma_collection, settings.embedding_model)

    def _get_collection(self):
        """Obtiene (o crea) la colección con distancia COSENO en el índice HNSW."""
        return self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=None,  # Los vectores los calculamos nosotros.
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        """
        Calcula embeddings normalizados (norma 1) con all-MiniLM-L6-v2.

        Normalizar hace que la similitud coseno sea simplemente el producto punto.
        """
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Cargando modelo de embeddings %s ...", self._model_name)
            self._model = SentenceTransformer(self._model_name, device="cpu")
        vectors = self._model.encode(
            texts, batch_size=EMBED_BATCH_SIZE, normalize_embeddings=True, show_progress_bar=False
        )
        return vectors.tolist()

    def embed(self, texts: list[str]) -> list[list[float]]:
        """
        Embeddings públicos con el mismo modelo del índice. Los usa el selector
        few-shot en modo "coseno" para no cargar un segundo modelo en memoria.
        """
        return self._embed(texts)

    def count(self) -> int:
        """Número de fragmentos indexados actualmente."""
        return self._collection.count()

    def ingest(self, corpus_path: Path, reset: bool = True) -> IngestReport:
        """
        Lee, fragmenta, vectoriza e indexa todo el corpus.

        Args:
            corpus_path: Carpeta del corpus.
            reset: Si es True, borra la colección antes de indexar para que no
                queden fragmentos de documentos eliminados o modificados.

        Returns:
            ``IngestReport`` con el conteo de archivos, secciones y fragmentos.
        """
        sections, files = load_corpus(corpus_path)
        chunks = build_chunks(sections)

        if reset:
            self._client.delete_collection(self._collection_name)
            self._collection = self._get_collection()

        if chunks:
            embeddings = self._embed([c.embedding_text() for c in chunks])
            self._collection.upsert(
                ids=[c.id for c in chunks],
                embeddings=embeddings,
                documents=[c.text for c in chunks],
                metadatas=[c.metadata() for c in chunks],
            )
        # Se guarda la huella del corpus indexado: is_stale() la compara al arrancar.
        self._fingerprint_path.write_text(corpus_fingerprint(corpus_path), encoding="utf-8")
        logger.info("Ingesta: %d archivos, %d secciones, %d fragmentos.", files, len(sections), len(chunks))
        return IngestReport(files=files, sections=len(sections), chunks=len(chunks))

    def is_stale(self, corpus_path: Path) -> bool:
        """
        True si el índice está vacío o no corresponde al corpus actual.

        Compara la huella SHA-256 del corpus en disco con la guardada en la última
        ingesta. Así, al añadir o editar un documento y reiniciar el contenedor, el
        bot re-indexa solo, sin tener que borrar el volumen de ChromaDB.
        """
        if self.count() == 0 or not self._fingerprint_path.is_file():
            return True
        stored = self._fingerprint_path.read_text(encoding="utf-8").strip()
        return stored != corpus_fingerprint(corpus_path)

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        """
        Recupera los ``top_k`` fragmentos más similares a la pregunta.

        Args:
            query: Pregunta del usuario.
            top_k: Número de fragmentos a devolver (k = 4 en el proyecto).

        Returns:
            Lista ordenada de mayor a menor similitud; vacía si la pregunta está
            vacía o el índice no tiene documentos.

        Raises:
            ValueError: Si ``top_k`` < 1.
        """
        if top_k < 1:
            raise ValueError(f"top_k debe ser >= 1, se recibió {top_k}.")
        if not query or not query.strip() or self.count() == 0:
            return []

        result = self._collection.query(
            query_embeddings=self._embed([query.strip()]),
            n_results=min(top_k, self.count()),
            include=["documents", "metadatas", "distances"],
        )
        # Chroma devuelve listas de listas (una por consulta); usamos la primera.
        return [
            RetrievedChunk(
                text=document,
                source=metadata["source"],
                page=metadata["page"],
                title=metadata.get("title", ""),
                score=1.0 - distance,  # distancia coseno → similitud coseno.
            )
            for document, metadata, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0]
            )
        ]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def format_context(chunks: Iterable[RetrievedChunk]) -> str:
    """
    Formatea los fragmentos recuperados para inyectarlos en el prompt del
    generador, numerados y con su cita lista para copiar.

    Ejemplo de salida:
        [1] Fuente: patrones_distribuidos.md | Sección 3: Circuit Breaker | score 0.71
        <texto del fragmento>
    """
    blocks = [
        f"[{i}] Fuente: {c.source} | {c.page} | score {c.score:.2f}\n{c.text}"
        for i, c in enumerate(chunks, start=1)
    ]
    return "\n\n".join(blocks) if blocks else "(No se recuperaron fragmentos del corpus.)"


def corpus_fingerprint(corpus_path: Path) -> str:
    """
    Huella SHA-256 del corpus: ruta relativa + contenido de cada archivo indexable,
    en orden determinista. Cambia si se añade, borra, renombra o edita un documento.
    """
    digest = hashlib.sha256()
    for path in sorted(corpus_path.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS and path.name not in EXCLUDED_FILES:
            digest.update(path.relative_to(corpus_path).as_posix().encode("utf-8"))
            digest.update(path.read_bytes())
    return digest.hexdigest()


def _chunk_id(source: str, page: str, index: int) -> str:
    """ID determinista: los primeros 16 hex del SHA-1 de 'fuente|página|índice'."""
    return hashlib.sha1(f"{source}|{page}|{index}".encode("utf-8")).hexdigest()[:16]


def _title_from_filename(path: Path) -> str:
    """
    "01_cisa_modelo_madurez_confianza_cero_v2_es.pdf" → "cisa modelo madurez confianza cero v2".
    Quita el prefijo numérico de orden y el sufijo de idioma "_es".
    """
    stem = re.sub(r"^\d+[_\-\s]*", "", path.stem)
    stem = re.sub(r"[_\-]es$", "", stem)
    return re.sub(r"[_\-]+", " ", stem).strip() or path.stem


def _normalize_whitespace(text: str) -> str:
    """Colapsa saltos de línea y espacios múltiples en un solo espacio."""
    return re.sub(r"\s+", " ", text).strip()


def _markdown_title(raw: str) -> str | None:
    """Devuelve el texto del primer encabezado '# ' (título del documento)."""
    match = re.search(r"^#\s+(.+?)\s*$", raw, re.MULTILINE)
    return match.group(1).strip() if match else None


def _strip_title_line(text: str) -> str:
    """Elimina la línea '# Título' del preámbulo (ya se guarda como metadato)."""
    return re.sub(r"^#\s+.+$", "", text, count=1, flags=re.MULTILINE)


# ---------------------------------------------------------------------------
# Interfaz de línea de comandos
# ---------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> None:
    """
    CLI del RAG:
        python -m src.rag ingest                      # (re)indexa data/corpus
        python -m src.rag search "pregunta" --k 4     # prueba de recuperación
    """
    from src.config import settings

    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingesta y búsqueda del RAG.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ingest", help="Indexa el corpus en ChromaDB.")
    search_cmd = sub.add_parser("search", help="Busca los top-k fragmentos.")
    search_cmd.add_argument("query")
    search_cmd.add_argument("--k", type=int, default=settings.rag_top_k)
    args = parser.parse_args(argv)

    index = RagIndex.from_settings()
    if args.command == "ingest":
        report = index.ingest(settings.corpus_path)
        print(f"Indexados {report.chunks} fragmentos de {report.sections} secciones "
              f"en {report.files} archivos.")
    else:
        for i, chunk in enumerate(index.search(args.query, args.k), start=1):
            print(f"[{i}] score={chunk.score:.4f} | {chunk.source} | {chunk.page}")
            print(f"    {chunk.text[:160]}...")


if __name__ == "__main__":
    main()
