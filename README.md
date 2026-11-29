# Agente de IA para Arquitectura de Software

Agente conversacional especializado en **Arquitectura de Software**, construido para la asignatura *Arquitectura de Software (Corte 3)* bajo la modalidad **Ruta 2: Few-Shot Dinámico**.

- **Canal:** responde por **Telegram**.
- **Contenido:** cada respuesta se apoya en un corpus documental (RAG) y **cita documento y sección**.
- **Cálculos:** la disponibilidad y el downtime los resuelve una **herramienta propia y determinista**.
- **Trazas:** toda decisión queda registrada en `logs/traces.jsonl`.

**Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software

> **Estado:** las 6 fases están completas y verificadas en local, con 397 pruebas, evaluación real, trazas reales e imagen Docker construida y probada (`docker compose up` → "Application started"). Queda pendiente del autor el despliegue en la VM de Azure; los pasos están en la [sección 9](#9-despliegue-en-azure-vm-ubuntu-2404--standard_b2s).

## Contenido
1. [Stack tecnológico](#1-stack-tecnológico)
2. [Pipeline de 5 etapas](#2-pipeline-de-5-etapas)
3. [Estructura del repositorio](#3-estructura-del-repositorio)
4. [Módulos](#4-módulos)
5. [Resultados de la evaluación](#5-resultados-de-la-evaluación)
6. [Separación de datos: cero fuga](#6-separación-de-datos-cero-fuga)
7. [Configuración (.env)](#7-configuración-env)
8. [Ejecución local (reproducible)](#8-ejecución-local-reproducible)
9. [Despliegue en Azure VM](#9-despliegue-en-azure-vm-ubuntu-2404--standard_b2s)
10. [Documentación y decisiones](#10-documentación-y-decisiones)

---

## 1. Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Lenguaje y orquestación | Python 3.11 puro, con flujo explícito `if / elif / else` (sin agentes prefabricados) |
| LLM | DeepSeek `deepseek-chat` vía SDK `openai` (`base_url=https://api.deepseek.com`): clasificador JSON y generador |
| Base vectorial | ChromaDB persistente en `./data/chroma_db` (distancia coseno) |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers, CPU local, 384 dimensiones) |
| Extracción | `pypdf` (PDF, por página) y lectura nativa (`.md` por sección, `.txt`) |
| Canal | Telegram Bot API, `python-telegram-bot` 21 (long polling) |
| Despliegue | Docker y docker-compose (`restart: unless-stopped`) en una VM Azure Ubuntu 24.04 `Standard_B2s` |

## 2. Pipeline de 5 etapas

```
Mensaje Telegram ─► src/bot.py (límite de tasa, "escribiendo...", asyncio.to_thread)
   │
   ▼
[1] CLASIFICACIÓN   deepseek-chat · temperature=0 · response_format=json_object
                    → {"categoria", "operacion", "parametros", "razon"}   (respaldo: conceptual)
   ▼
[2] ENRUTAMIENTO    Agent.plan_route() — if / elif explícito
                    ├─ calculo                         → HERRAMIENTA  src/calculator.py (no consulta el RAG)
                    ├─ conceptual · patron · tradeoff  → RAG          top_k=4 con fuente y sección
                    └─ directo                         → DIRECTO      sin RAG ni herramienta
   ▼
[3] FEW-SHOT        3 ejemplos de data/examples.json de la MISMA categoría (ordenados por Jaccard)
   ▼
[4] GENERACIÓN      [system con reglas de citación] + [3 ejemplos] + [contexto + pregunta] · temperature=0.3
   ▼
[5] TRAZA           logs/traces.jsonl ─► respuesta al usuario
```

## 3. Estructura del repositorio

```
.
├── src/
│   ├── config.py           # Configuración inmutable (dataclass frozen) + require_secrets()
│   ├── calculator.py       # Herramienta: serie, paralelo, k-de-n, downtime (execute() nunca lanza)
│   ├── rag.py              # Lectura PDF/MD/TXT, chunking 800/150, embeddings, ChromaDB, search()
│   ├── prompts.py          # Prompts del clasificador, el generador y la ruta directa
│   ├── fewshot.py          # Etapa 3: carga y selección dinámica de ejemplos
│   ├── traces.py           # Etapa 5: trazas JSONL
│   ├── router.py           # Etapas 1–5: classify, plan_route (if/elif), generate, Agent.answer
│   └── bot.py              # Telegram long polling
├── data/
│   ├── corpus/             # 7 síntesis + adr_dominio/ (3 ADRs) + FUENTES.md (24 referencias)
│   ├── examples.json       # Banco few-shot: 100 ejemplos (25 × 4 categorías)
│   ├── build_examples.py   # Generador reproducible del banco
│   └── chroma_db/          # Índice vectorial (generado, no versionado)
├── eval/
│   ├── eval_rag_dataset.json       # 18 preguntas con documento y sección esperados
│   ├── eval_compare_dataset.json   # 10 preguntas nuevas (cero fuga)
│   ├── metrics.py                  # Hit Rate, MRR, rúbrica C1–C5, detector de fuga
│   ├── evaluate_rag.py · compare_fewshot.py
│   └── results/                    # Informes reales (v1_* = corrida previa a la corrección)
├── tests/                  # 397 pruebas pytest (DeepSeek y Telegram simulados)
├── docs/
│   ├── adr/                # ADR-001 (modelo + few-shot), ADR-002 (RAG), ADR-003 (enrutamiento)
│   ├── GUIA_SUSTENTACION.md
│   └── TRAZAS_EVIDENCIA.md # 13 conversaciones reales + 2 fallos de decisión corregidos
├── logs/                   # traces.jsonl (no versionado) · traces_evidencia.jsonl (versionado)
├── Dockerfile · docker-compose.yml · requirements.txt · .env.example · pytest.ini
```

## 4. Módulos

### Herramienta de cálculo (`src/calculator.py`)

| Operación | Fórmula | Parámetros JSON |
|-----------|---------|-----------------|
| `serie` | $A = \prod A_i$ | `{"availabilities": [0.99, 0.999]}` |
| `paralelo` | $A = 1 - \prod (1 - A_i)$ | `{"availabilities": [0.99, 0.99]}` |
| `k_de_n` | $A = \sum_{i=k}^{n} \binom{n}{i} a^i (1-a)^{n-i}$ | `{"k": 2, "n": 3, "availability": 0.99}` |
| `downtime` | $(1 - A) \cdot 8760$ h, con $A = 1 - 10^{-\text{nueves}}$ | `{"availability": 0.999}` o `{"nines": 3}` |

- **Validación.** Las probabilidades deben estar en $(0, 1]$, las listas no pueden estar vacías y $k$, $n$ deben ser enteros con $1 \le k \le n$. Si llega `99.9`, el error sugiere dividir entre 100.
- **Robustez.** `execute()` devuelve un `CalculationResult` inmutable y nunca tumba el bot.
- **Pruebas.** 100 % de cobertura.

### RAG (`src/rag.py`), ver [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md)
- **Lectura.** Una sección citable por página de PDF (`"Página N"`) o por encabezado `##` (`"Sección N: Título"`).
- **Chunking.** 800 caracteres con 150 de solapamiento, siempre dentro de la sección.
- **Metadatos y IDs.** `source`, `page`, `title`, `chunk_index`, `doc_type`; IDs SHA-1 deterministas.
- **Corpus actual.** 10 documentos, 66 secciones, 94 fragmentos.

### Motor de decisión (`src/router.py`), ver [ADR-003](docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md)
- `Agent.answer()` nunca lanza excepciones.
- **Respaldos ante fallas:**
  - clasificador caído → `conceptual`;
  - herramienta con error → pide los datos;
  - RAG caído → declara que no hay contexto;
  - generador caído → mensaje fijo.
- **Inyección de dependencias** mediante `Protocol`: pytest usa `FakeLLM` y `FakeRetriever` y no gasta tokens.

### Few-shot dinámico (`src/fewshot.py` + `data/examples.json`), ver [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md)
- **Banco.** 100 ejemplos, 25 por cada categoría técnica, generados por `data/build_examples.py`:
  - las citas se insertan con la etiqueta exacta del corpus;
  - los cálculos salen de la herramienta.
- **Validación.** `tests/test_examples_bank.py` exige que cada ejemplo cumpla las reglas del generador.
- **Selección.** Ejemplos de la misma categoría, ordenados por Jaccard, N = 3.
- **Modos.** `FEWSHOT_MODE` = `categoria` | `coseno` | `ninguno`.

### Bot (`src/bot.py`)
- Long polling.
- Acción `typing` cada 4 s mientras el pipeline corre en un hilo.
- Límite de 8 mensajes por minuto por usuario.
- División de respuestas en partes de 4096 caracteres.
- `error_handler` global.
- `httpx` en WARNING, para no filtrar el token en los logs.

## 5. Resultados de la evaluación

Todos los números provienen de ejecuciones reales (2026-11-29) y se pueden reproducir con los comandos de la [sección 8](#8-ejecución-local-reproducible).

### 5.1 RAG: Hit Rate @ k=4 ([informe completo](eval/results/rag_eval.md))

Hay acierto si el **documento y la sección** esperados aparecen entre los 4 fragmentos recuperados (18 preguntas, `eval/eval_rag_dataset.json`).

| Métrica | Resultado |
|---------|-----------|
| **Hit Rate @ 4** | **14/18 = 77,8 %** |
| MRR @ 4 | 0,750 (13 de 14 aciertos en la posición 1) |

| Fallo | Diagnóstico ([ADR-002 §5](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md#5-resultado-de-la-evaluación-y-análisis-fase-5)) |
|-------|------|
| RAG-02 (redundancia activa/pasiva) | Sección larga y densa: el término compite con muchos otros conceptos. |
| RAG-11 (capa anticorrupción) | Recuperó la sección **vecina** del mismo documento. |
| RAG-12 (reglas de Vernon) | Un nombre propio aporta poco a un modelo semántico; lo resolvería una búsqueda híbrida con BM25. |
| RAG-15 (aislamiento de la saga) | Recuperó la sección **vecina** del mismo documento. |

Causa común: `all-MiniLM-L6-v2` está entrenado sobre todo en inglés. Las mejoras recomendadas, sin aplicar para no sobreajustar al conjunto de prueba, son búsqueda híbrida, un modelo multilingüe y re-ranking.

### 5.2 Few-shot: con vs. sin ejemplos ([informe](eval/results/compare_fewshot.md) · [respuestas completas](eval/results/compare_fewshot_respuestas.md))

**Diseño controlado.** La misma clasificación, el mismo system prompt y los mismos fragmentos RAG o el mismo resultado de la herramienta (`Agent.plan_route` se ejecuta una vez). La única variable es la inyección de los 3 ejemplos.

**Criterio escrito:** rúbrica de 5 puntos, derivada de las reglas del generador.

| Criterio | Ruta RAG | Ruta HERRAMIENTA |
|----------|----------|------------------|
| C1 anclaje | ≥ 1 cita que coincide con un fragmento recuperado | Disponibilidad exacta de la herramienta |
| C2 fidelidad | 0 citas a secciones no recuperadas | Downtime exacto |
| C3 fuentes | Línea final `Fuentes:` | Ídem |
| C4 extensión | Entre 80 y 250 palabras | Ídem |
| C5 formato | Sin `#`, `**` ni tablas | Ídem |

| Corrida | Sin few-shot | Con few-shot | Hallazgo |
|---------|--------------|--------------|----------|
| v1 ([informe](eval/results/v1_compare_fewshot.md)) | 5,00/5 | **4,60/5** | CMP-03 **copió una cita de CQRS de un ejemplo** que no estaba en su contexto (3 citas inválidas). Los ejemplos de cálculo (37–63 palabras) enseñaron a responder por debajo del mínimo de 80. |
| v2 (corregida) | 5,00/5 | **5,00/5** | 0 citas inválidas. Con few-shot: más citas válidas (3,1 frente a 2,8) y respuestas más concisas (162 frente a 178 palabras). |

**Conclusión.**
- Con un system prompt estricto, el few-shot no mejora el cumplimiento de formato, que ya está en el techo.
- Aporta densidad de citas y concisión.
- Su riesgo real es la **calidad del banco**.
- Limitación: son 10 preguntas y la rúbrica mide formato, no contenido.

### 5.3 Trazas reales ([TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md))

Son 13 conversaciones reales que cubren las 5 categorías (`conceptual` × 4, `patron` × 2, `calculo` × 3, `tradeoff` × 2, `directo` × 2). Incluyen **2 fallos de decisión con su corrección verificada**:
1. **Alucinación de una cita desde un ejemplo few-shot (CMP-03).** Se corrigió con una advertencia en los ejemplos y un recordatorio de citación.
2. **Clasificación de ATAM inconsistente con el banco.** Se corrigió alineando el prompt del clasificador con las etiquetas del banco.

La latencia en caliente va de 2 a 5 s por mensaje (mediana de 3,1 s). El primer mensaje tarda unos 27 s por el arranque en frío.

## 6. Separación de datos: cero fuga

Declaración explícita: **ninguna pregunta usada para evaluar el few-shot aparece en el banco de ejemplos, ni literal ni reformulada.**

| Conjunto | Archivo | Uso | Relación con los otros |
|----------|---------|-----|------------------------|
| Banco few-shot | `data/examples.json` (100) | Se inyecta en el prompt en producción | Los temas de las 10 preguntas de comparación (vista de procesos, regla de dependencia, CQRS en módulos de mucha lectura, Strangler Fig, Bulkhead, CAP en saldos, rendimiento frente a modificabilidad, microservicios en un equipo pequeño, serie 99,95/99,8/99,9, quórum 3-de-5) se **excluyeron** del banco al construirlo. |
| Comparación few-shot | `eval/eval_compare_dataset.json` (10) | Solo evaluación | Verificado automáticamente antes de cada ejecución (`python -m eval.compare_fewshot --only-leakage`): ninguna coincidencia literal, Jaccard máximo de 0,357 (umbral 0,5) y coseno máximo de 0,804 (umbral 0,90). |
| Evaluación RAG | `eval/eval_rag_dataset.json` (18) | Solo recuperación (sin LLM ni few-shot) | Mide el índice, no el generador, así que el banco no interviene. |

- **El detector funciona.** En su primera ejecución encontró una fuga real: CMP-10 frente a CAL-018 (Jaccard 0,50). Se corrigió **el banco**, no la prueba.
- **Regresión.** `tests/test_examples_bank.py::test_no_lexical_leakage_against_compare_dataset` mantiene la garantía léxica en cada `pytest`.

## 7. Configuración (`.env`)

```bash
cp .env.example .env     # completar DEEPSEEK_API_KEY y TELEGRAM_BOT_TOKEN (nunca se versiona)
```

| Variable | Descripción | Por defecto |
|----------|-------------|-------------|
| `DEEPSEEK_API_KEY` | Clave de la API de DeepSeek | *(obligatoria)* |
| `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL` | Endpoint y modelo | `https://api.deepseek.com` / `deepseek-chat` |
| `TELEGRAM_BOT_TOKEN` | Token de @BotFather | *(obligatoria)* |
| `CHROMA_PATH` / `CORPUS_PATH` / `CHROMA_COLLECTION` | RAG | `./data/chroma_db` / `./data/corpus` / `arquitectura_software` |
| `EMBEDDING_MODEL` / `RAG_TOP_K` | Embeddings y k | `all-MiniLM-L6-v2` / `4` |
| `EXAMPLES_PATH` / `FEWSHOT_N` / `FEWSHOT_MODE` | Few-shot | `./data/examples.json` / `3` / `categoria` |
| `TRACES_PATH` / `LOG_LEVEL` | Trazas y logs | `./logs/traces.jsonl` / `INFO` |

Seguridad:
- `.env` está en `.gitignore` y en `.dockerignore`.
- `settings.require_secrets()` detiene el bot si faltan las credenciales.
- Ningún commit contiene claves (verificado con `git diff --cached` antes de cada commit).

## 8. Ejecución local (reproducible)

> Requiere **Python 3.11**. En 3.13 no existen wheels de `torch==2.5.1` ni de `chroma-hnswlib==0.7.6`.

```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
py -3.11 -m venv .venv            # Linux/macOS: python3.11 -m venv .venv
.venv\Scripts\activate             # Linux/macOS: source .venv/bin/activate
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cp .env.example .env               # y completar las 2 credenciales

pytest -q                          # 397 pruebas (no gasta tokens)
python -m src.rag ingest           # indexa el corpus → 94 fragmentos
python -m src.router "¿Qué disponibilidad tienen dos servidores de 99 % en paralelo?"   # respuesta + traza
python -m src.bot                  # bot de Telegram en long polling

# Evaluación
python data/build_examples.py                  # regenera el banco (determinista)
python -m eval.evaluate_rag                    # Hit Rate @ 4 → eval/results/rag_eval.md
python -m eval.compare_fewshot --only-leakage  # chequeo de fuga (sin tokens)
python -m eval.compare_fewshot                 # con vs. sin few-shot (~30 llamadas a DeepSeek)
```

Con Docker en local: `docker compose up -d --build` y después `docker compose logs -f`.

## 9. Despliegue en Azure (VM Ubuntu 24.04 · `Standard_B2s`)

El bot usa **long polling**: solo hace conexiones **salientes** a Telegram y DeepSeek. No hace falta abrir puertos de entrada (excepto SSH), ni dominio, ni certificados.

**1. Crear la VM** (Azure CLI, o el portal con los mismos valores):
```bash
az group create --name rg-agente-arq --location eastus
az vm create --resource-group rg-agente-arq --name vm-agente-arq \
  --image Ubuntu2404 --size Standard_B2s \
  --admin-username azureuser --generate-ssh-keys
# Opcional: restringir SSH a tu IP en el NSG que crea az vm create.
ssh azureuser@<IP_PUBLICA>
```

**2. Instalar Docker Engine y el plugin compose** (repositorio oficial de Docker):
```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl git
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update && sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER && newgrp docker
sudo systemctl enable docker       # Docker arranca con la VM → el bot también (restart: unless-stopped)
```

**3. Clonar, configurar y levantar:**
```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
cp .env.example .env && nano .env  # pegar DEEPSEEK_API_KEY y TELEGRAM_BOT_TOKEN
mkdir -p data/chroma_db logs       # volúmenes; el usuario azureuser tiene UID 1000, igual que el del contenedor
docker compose up -d --build       # el primer arranque indexa el corpus automáticamente
docker compose logs -f             # esperar a "Bot iniciado en modo Long Polling."
```

**4. Verificar la operación 24/7:**
```bash
docker compose ps                  # STATUS: Up
sudo reboot                        # tras reiniciar, el contenedor vuelve solo
tail -f logs/traces.jsonl          # trazas de las conversaciones reales
```

**Actualizar:** `git pull && docker compose up -d --build`. **Re-indexar el corpus:** `docker compose run --rm agente python -m src.rag ingest`.

## 10. Documentación y decisiones

| Documento | Contenido |
|-----------|-----------|
| [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md) | DeepSeek + few-shot dinámico: alternativas (GPT-4o, LLM local, fine-tuning, zero-shot) y hallazgos v1 frente a v2 |
| [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md) | Chunking 800/150 por sección, MiniLM local, metadatos y análisis del 77,8 % |
| [ADR-003](docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md) | Clasificación JSON + `if/elif` frente a agentes autónomos, y el fallo de clasificación de ATAM |
| [TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md) | 13 conversaciones reales y 2 fallos de decisión con su corrección verificada |
| [GUIA_SUSTENTACION.md](docs/GUIA_SUSTENTACION.md) | Recorrido del código fase por fase, preguntas probables y guion de demostración |
| [data/corpus/FUENTES.md](data/corpus/FUENTES.md) | Origen y referencias completas del corpus |
