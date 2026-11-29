"""
Módulo ``calculator`` — Herramienta propia de cálculo de disponibilidad.

Propósito:
    Resolver de forma EXACTA y DETERMINISTA los cálculos del dominio de
    Arquitectura de Software que un LLM no debe "adivinar":

    1. Disponibilidad de componentes en **serie**    : A = A1 · A2 · ... · An
    2. Disponibilidad de componentes en **paralelo** : A = 1 − (1−A1)·...·(1−An)
    3. Redundancia **k-de-n** (componentes idénticos):
           A = Σ_{i=k}^{n} C(n, i) · a^i · (1−a)^(n−i)
    4. **Downtime** anual esperado: (1 − A) · 8760 horas
       (también a partir de los "nueves": 3 nueves → 0.999).

Decisiones de diseño:
    - Funciones puras (sin estado ni efectos secundarios): fáciles de probar.
    - Las funciones matemáticas LANZAN ``CalculatorError`` ante entradas
      inválidas (fail fast, mensaje descriptivo en español).
    - El punto de entrada para el bot es ``execute()``: NUNCA lanza excepciones,
      siempre devuelve un ``CalculationResult`` con ``ok=True`` o con el error
      explicado. Así una entrada mal extraída por el clasificador no tumba el bot.
    - Las probabilidades deben estar en (0, 1]. Un 0 significa un componente
      que nunca funciona (no tiene sentido arquitectónico) y valores > 1 suelen
      ser porcentajes mal escritos (99.9 en vez de 0.999); el error lo sugiere.
"""

import math
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

# ---------------------------------------------------------------------------
# Constantes del dominio
# ---------------------------------------------------------------------------
HOURS_PER_YEAR = 365 * 24  # 8760 h: año no bisiesto, convención estándar de SLA.
MINUTES_PER_HOUR = 60
SECONDS_PER_MINUTE = 60
MAX_NINES = 9  # Más de 9 nueves es irreal y genera problemas de precisión float.

# Nombres de operación que acepta ``execute()`` (los usa el clasificador JSON).
OP_SERIES = "serie"
OP_PARALLEL = "paralelo"
OP_K_OF_N = "k_de_n"
OP_DOWNTIME = "downtime"
SUPPORTED_OPERATIONS = (OP_SERIES, OP_PARALLEL, OP_K_OF_N, OP_DOWNTIME)


class CalculatorError(ValueError):
    """Error de validación de entradas de la calculadora (mensaje en español)."""


@dataclass(frozen=True)
class CalculationResult:
    """
    Resultado inmutable que ``execute()`` entrega al router.

    Atributos:
        ok: True si el cálculo se realizó; False si hubo error de validación.
        operation: Operación solicitada (serie, paralelo, k_de_n, downtime).
        inputs: Parámetros recibidos (para la traza en logs/traces.jsonl).
        output: Valores calculados (disponibilidad, downtime...) o vacío si falló.
        error: Mensaje descriptivo del error, o None si ``ok`` es True.
    """

    ok: bool
    operation: str
    inputs: Mapping[str, Any]
    output: Mapping[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serializa el resultado a un dict apto para JSON (trazas y prompt)."""
        return {
            "ok": self.ok,
            "operation": self.operation,
            "inputs": dict(self.inputs),
            "output": dict(self.output),
            "error": self.error,
        }


# ---------------------------------------------------------------------------
# Validaciones (se usan en todas las funciones públicas)
# ---------------------------------------------------------------------------
def _validate_probability(value: Any, name: str = "disponibilidad") -> float:
    """
    Verifica que ``value`` sea un número real en el intervalo (0, 1].

    Args:
        value: Valor a validar.
        name: Nombre del parámetro, para que el mensaje de error sea claro.

    Returns:
        El valor convertido a ``float``.

    Raises:
        CalculatorError: Si no es numérico, es NaN/infinito o está fuera de (0, 1].
    """
    # bool es subclase de int en Python: True pasaría como 1. Se rechaza explícito.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CalculatorError(f"La {name} debe ser un número, se recibió {value!r}.")
    number = float(value)
    if not math.isfinite(number):
        raise CalculatorError(f"La {name} debe ser un número finito, se recibió {value!r}.")
    if number > 1:
        # Caso típico: el usuario escribió un porcentaje (99.9) en lugar de 0.999.
        raise CalculatorError(
            f"La {name} debe estar en (0, 1], se recibió {value}. "
            f"Si es un porcentaje, divídelo entre 100 (ej. {value}% → {number / 100:g})."
        )
    if number <= 0:
        raise CalculatorError(f"La {name} debe estar en (0, 1], se recibió {value}.")
    return number


def _validate_probability_list(values: Any) -> list[float]:
    """
    Verifica que ``values`` sea una lista/tupla no vacía de probabilidades válidas.

    Args:
        values: Secuencia de disponibilidades de los componentes.

    Returns:
        Nueva lista de floats validados (no se modifica la entrada original).

    Raises:
        CalculatorError: Si no es una secuencia, está vacía o algún valor es inválido.
    """
    # str también es Sequence; se excluye para no iterar caracteres.
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise CalculatorError(
            f"Se esperaba una lista de disponibilidades, se recibió {values!r}."
        )
    if len(values) == 0:
        raise CalculatorError("La lista de disponibilidades no puede estar vacía.")
    return [
        _validate_probability(v, f"disponibilidad del componente {i + 1}")
        for i, v in enumerate(values)
    ]


def _validate_positive_int(value: Any, name: str) -> int:
    """
    Verifica que ``value`` sea un entero >= 1 (acepta 3.0 pero no 3.5 ni True).

    Raises:
        CalculatorError: Si no es entero o es menor que 1.
    """
    if isinstance(value, bool):
        raise CalculatorError(f"'{name}' debe ser un entero, se recibió {value!r}.")
    if isinstance(value, float) and value.is_integer():
        value = int(value)  # El LLM a veces devuelve 3.0 en el JSON.
    if not isinstance(value, int):
        raise CalculatorError(f"'{name}' debe ser un entero, se recibió {value!r}.")
    if value < 1:
        raise CalculatorError(f"'{name}' debe ser >= 1, se recibió {value}.")
    return value


# ---------------------------------------------------------------------------
# Cálculos de disponibilidad
# ---------------------------------------------------------------------------
def series_availability(availabilities: Sequence[float]) -> float:
    """
    Disponibilidad de componentes en SERIE: el sistema funciona solo si TODOS
    funcionan, así que se multiplican las probabilidades (eventos independientes).

    Ejemplo: [0.99, 0.999] → 0.99 · 0.999 = 0.98901

    Args:
        availabilities: Disponibilidad de cada componente, cada una en (0, 1].

    Returns:
        Disponibilidad compuesta del sistema en (0, 1].
    """
    values = _validate_probability_list(availabilities)
    return math.prod(values)


def parallel_availability(availabilities: Sequence[float]) -> float:
    """
    Disponibilidad de componentes en PARALELO (redundancia activa): el sistema
    falla solo si TODOS fallan. Se calcula con el complemento:
        A = 1 − Π (1 − Ai)

    Ejemplo: [0.99, 0.99] → 1 − 0.01 · 0.01 = 0.9999

    Args:
        availabilities: Disponibilidad de cada réplica, cada una en (0, 1].

    Returns:
        Disponibilidad compuesta del sistema en (0, 1].
    """
    values = _validate_probability_list(availabilities)
    probability_all_fail = math.prod(1 - a for a in values)
    return 1 - probability_all_fail


def k_of_n_availability(k: int, n: int, availability: float) -> float:
    """
    Redundancia k-de-n con componentes IDÉNTICOS: el sistema funciona si al
    menos ``k`` de los ``n`` componentes funcionan. Es una distribución binomial:
        A = Σ_{i=k}^{n} C(n, i) · a^i · (1 − a)^(n − i)

    Casos particulares (útiles para explicar en la sustentación):
        - k = n → equivale a SERIE      (a^n)
        - k = 1 → equivale a PARALELO   (1 − (1 − a)^n)
        - Ej. quórum 2-de-3 con a = 0.99 → 0.999702

    Args:
        k: Mínimo de componentes que deben funcionar (1 <= k <= n).
        n: Número total de componentes.
        availability: Disponibilidad individual de cada componente, en (0, 1].

    Returns:
        Disponibilidad del sistema en (0, 1].

    Raises:
        CalculatorError: Si k o n no son enteros válidos, k > n, o a fuera de (0, 1].
    """
    k = _validate_positive_int(k, "k")
    n = _validate_positive_int(n, "n")
    if k > n:
        raise CalculatorError(f"Debe cumplirse 1 <= k <= n, se recibió k={k}, n={n}.")
    a = _validate_probability(availability)
    # math.fsum suma con precisión extendida para minimizar el error de redondeo.
    return math.fsum(
        math.comb(n, i) * a**i * (1 - a) ** (n - i) for i in range(k, n + 1)
    )


# ---------------------------------------------------------------------------
# Downtime (tiempo de inactividad) y "nueves"
# ---------------------------------------------------------------------------
def availability_from_nines(nines: int) -> float:
    """
    Convierte un número de "nueves" en disponibilidad: A = 1 − 10^(−nueves).

    Ejemplo: 3 nueves → 0.999 ; 5 nueves → 0.99999

    Args:
        nines: Cantidad de nueves, entero entre 1 y ``MAX_NINES``.

    Raises:
        CalculatorError: Si no es un entero en [1, MAX_NINES].
    """
    nines = _validate_positive_int(nines, "nueves")
    if nines > MAX_NINES:
        raise CalculatorError(f"'nueves' debe estar entre 1 y {MAX_NINES}, se recibió {nines}.")
    return 1 - 10 ** (-nines)


def annual_downtime(availability: float) -> dict[str, float]:
    """
    Tiempo de inactividad anual esperado para una disponibilidad dada:
        downtime_horas = (1 − A) · 8760

    Ejemplo: A = 0.999 → 8.76 h/año ≈ 525.6 min/año

    Args:
        availability: Disponibilidad del sistema, en (0, 1].

    Returns:
        Diccionario NUEVO con ``hours``, ``minutes`` y ``seconds`` por año.
    """
    a = _validate_probability(availability)
    hours = (1 - a) * HOURS_PER_YEAR
    minutes = hours * MINUTES_PER_HOUR
    return {
        "hours": hours,
        "minutes": minutes,
        "seconds": minutes * SECONDS_PER_MINUTE,
    }


def _summary(availability: float) -> dict[str, float]:
    """
    Arma la salida estándar de cualquier cálculo: disponibilidad (fracción y
    porcentaje) más su downtime anual, redondeados para presentarlos al usuario.
    """
    downtime = annual_downtime(availability)
    return {
        "availability": round(availability, 10),
        "availability_percent": round(availability * 100, 8),
        "downtime_hours_per_year": round(downtime["hours"], 4),
        "downtime_minutes_per_year": round(downtime["minutes"], 2),
    }


# ---------------------------------------------------------------------------
# Punto de entrada para el router / bot (nunca lanza excepciones)
# ---------------------------------------------------------------------------
def execute(operation: str, params: Mapping[str, Any] | None) -> CalculationResult:
    """
    Despacha la operación pedida por el clasificador con un ``if / elif``
    explícito y captura cualquier error de validación.

    Formato esperado de ``params`` según la operación:
        - "serie" / "paralelo": {"availabilities": [0.99, 0.999, ...]}
        - "k_de_n":             {"k": 2, "n": 3, "availability": 0.99}
        - "downtime":           {"availability": 0.999}  o  {"nines": 3}

    Args:
        operation: Nombre de la operación (ver ``SUPPORTED_OPERATIONS``).
        params: Parámetros numéricos extraídos de la consulta del usuario.

    Returns:
        ``CalculationResult`` con ``ok=True`` y la salida, o ``ok=False`` y el error.
    """
    # Copia defensiva: la traza guarda exactamente lo recibido, sin alterarlo.
    inputs = dict(params) if isinstance(params, Mapping) else {}
    op = operation.strip().lower() if isinstance(operation, str) else ""

    try:
        if not isinstance(params, Mapping):
            raise CalculatorError("Los parámetros deben ser un objeto JSON (diccionario).")

        if op == OP_SERIES:
            availability = series_availability(_require(inputs, "availabilities"))
        elif op == OP_PARALLEL:
            availability = parallel_availability(_require(inputs, "availabilities"))
        elif op == OP_K_OF_N:
            availability = k_of_n_availability(
                _require(inputs, "k"), _require(inputs, "n"), _require(inputs, "availability")
            )
        elif op == OP_DOWNTIME:
            # Se acepta la disponibilidad directa o la cantidad de "nueves".
            if "availability" in inputs:
                availability = _validate_probability(inputs["availability"])
            elif "nines" in inputs:
                availability = availability_from_nines(inputs["nines"])
            else:
                raise CalculatorError(
                    "Para 'downtime' se requiere 'availability' o 'nines'."
                )
        else:
            raise CalculatorError(
                f"Operación no soportada: {operation!r}. "
                f"Opciones válidas: {', '.join(SUPPORTED_OPERATIONS)}."
            )

        return CalculationResult(ok=True, operation=op, inputs=inputs, output=_summary(availability))

    except CalculatorError as exc:
        # Error esperado de validación: se devuelve explicado, el bot sigue vivo.
        return CalculationResult(ok=False, operation=op, inputs=inputs, error=str(exc))


def _require(params: Mapping[str, Any], key: str) -> Any:
    """Obtiene un parámetro obligatorio o lanza ``CalculatorError`` si falta."""
    if key not in params:
        raise CalculatorError(f"Falta el parámetro obligatorio '{key}'.")
    return params[key]
