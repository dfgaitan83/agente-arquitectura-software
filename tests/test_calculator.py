"""
Pruebas unitarias de ``src/calculator.py``.

Se organizan por función y siguen el patrón Arrange-Act-Assert. Los valores
esperados se calculan a mano (se indican en los comentarios) para poder
justificarlos en la sustentación. Se usa ``pytest.approx`` porque los cálculos
con float tienen error de redondeo del orden de 1e-16.

Ejecutar:  pytest -v tests/test_calculator.py
"""

import math

import pytest

from src.calculator import (
    HOURS_PER_YEAR,
    CalculatorError,
    annual_downtime,
    availability_from_nines,
    execute,
    k_of_n_availability,
    parallel_availability,
    series_availability,
)


# ---------------------------------------------------------------------------
# Serie
# ---------------------------------------------------------------------------
class TestSeriesAvailability:
    def test_multiplies_component_availabilities(self):
        # 0.99 · 0.999 = 0.98901
        assert series_availability([0.99, 0.999]) == pytest.approx(0.98901)

    def test_single_component_returns_same_value(self):
        assert series_availability([0.95]) == pytest.approx(0.95)

    def test_series_is_never_better_than_weakest_component(self):
        components = [0.999, 0.95, 0.9999]
        assert series_availability(components) < min(components)

    def test_accepts_tuple_and_does_not_mutate_input(self):
        components = [0.9, 0.9]
        series_availability(components)
        assert components == [0.9, 0.9]
        assert series_availability((0.9, 0.9)) == pytest.approx(0.81)

    def test_empty_list_raises(self):
        with pytest.raises(CalculatorError, match="vacía"):
            series_availability([])


# ---------------------------------------------------------------------------
# Paralelo
# ---------------------------------------------------------------------------
class TestParallelAvailability:
    def test_two_replicas(self):
        # 1 − (0.01 · 0.01) = 0.9999
        assert parallel_availability([0.99, 0.99]) == pytest.approx(0.9999)

    def test_heterogeneous_replicas(self):
        # 1 − (0.1 · 0.2) = 0.98
        assert parallel_availability([0.9, 0.8]) == pytest.approx(0.98)

    def test_parallel_is_never_worse_than_best_component(self):
        components = [0.9, 0.95, 0.8]
        assert parallel_availability(components) > max(components)

    def test_perfect_component_gives_perfect_system(self):
        assert parallel_availability([1.0, 0.5]) == pytest.approx(1.0)

    def test_empty_list_raises(self):
        with pytest.raises(CalculatorError):
            parallel_availability([])


# ---------------------------------------------------------------------------
# k-de-n
# ---------------------------------------------------------------------------
class TestKOfNAvailability:
    def test_quorum_2_of_3(self):
        # 3·0.99²·0.01 + 0.99³ = 0.029403 + 0.970299 = 0.999702
        assert k_of_n_availability(2, 3, 0.99) == pytest.approx(0.999702)

    def test_k_equals_n_matches_series(self):
        assert k_of_n_availability(4, 4, 0.95) == pytest.approx(series_availability([0.95] * 4))

    def test_k_equals_one_matches_parallel(self):
        assert k_of_n_availability(1, 3, 0.9) == pytest.approx(parallel_availability([0.9] * 3))

    def test_accepts_integral_floats_from_llm_json(self):
        assert k_of_n_availability(2.0, 3.0, 0.99) == pytest.approx(0.999702)

    @pytest.mark.parametrize(
        "k, n, expected_message",
        [
            (4, 3, "1 <= k <= n"),
            (0, 3, ">= 1"),
            (-1, 3, ">= 1"),
            (2.5, 3, "entero"),
            (True, 3, "entero"),
            ("2", 3, "entero"),
        ],
    )
    def test_invalid_k_or_n_raises(self, k, n, expected_message):
        with pytest.raises(CalculatorError, match=expected_message):
            k_of_n_availability(k, n, 0.99)


# ---------------------------------------------------------------------------
# Validación de probabilidades (común a todas las funciones)
# ---------------------------------------------------------------------------
class TestProbabilityValidation:
    @pytest.mark.parametrize("bad_value", [0, 0.0, -0.5, 1.0001, math.nan, math.inf])
    def test_out_of_range_or_non_finite_raises(self, bad_value):
        with pytest.raises(CalculatorError):
            series_availability([0.99, bad_value])

    @pytest.mark.parametrize("bad_value", ["0.99", None, True, [0.9]])
    def test_non_numeric_raises(self, bad_value):
        with pytest.raises(CalculatorError, match="número"):
            series_availability([bad_value])

    def test_percentage_error_suggests_dividing_by_100(self):
        with pytest.raises(CalculatorError, match="divídelo entre 100"):
            series_availability([99.9])

    def test_exactly_one_is_valid(self):
        assert series_availability([1, 1.0]) == 1.0

    @pytest.mark.parametrize("bad_list", ["0.99", 0.99, None, {"a": 0.9}])
    def test_non_sequence_raises(self, bad_list):
        with pytest.raises(CalculatorError, match="lista"):
            parallel_availability(bad_list)


# ---------------------------------------------------------------------------
# Nueves y downtime
# ---------------------------------------------------------------------------
class TestNinesAndDowntime:
    @pytest.mark.parametrize(
        "nines, expected", [(1, 0.9), (2, 0.99), (3, 0.999), (5, 0.99999)]
    )
    def test_availability_from_nines(self, nines, expected):
        assert availability_from_nines(nines) == pytest.approx(expected)

    @pytest.mark.parametrize("bad_nines", [0, 10, 2.5, "3"])
    def test_invalid_nines_raises(self, bad_nines):
        with pytest.raises(CalculatorError):
            availability_from_nines(bad_nines)

    def test_three_nines_downtime(self):
        # (1 − 0.999) · 8760 = 8.76 h = 525.6 min
        downtime = annual_downtime(0.999)
        assert downtime["hours"] == pytest.approx(8.76)
        assert downtime["minutes"] == pytest.approx(525.6)
        assert downtime["seconds"] == pytest.approx(31536)

    def test_five_nines_downtime_is_about_five_minutes(self):
        assert annual_downtime(0.99999)["minutes"] == pytest.approx(5.256)

    def test_full_availability_has_zero_downtime(self):
        assert annual_downtime(1.0)["hours"] == 0

    def test_hours_per_year_constant(self):
        assert HOURS_PER_YEAR == 8760


# ---------------------------------------------------------------------------
# execute(): punto de entrada del router (nunca lanza excepciones)
# ---------------------------------------------------------------------------
class TestExecute:
    def test_series_operation(self):
        result = execute("serie", {"availabilities": [0.99, 0.999]})
        assert result.ok is True
        assert result.error is None
        assert result.output["availability"] == pytest.approx(0.98901)
        # (1 − 0.98901) · 8760 = 96.2724 h
        assert result.output["downtime_hours_per_year"] == pytest.approx(96.2724)

    def test_parallel_operation(self):
        result = execute("paralelo", {"availabilities": [0.99, 0.99]})
        assert result.ok
        assert result.output["availability_percent"] == pytest.approx(99.99)

    def test_k_of_n_operation(self):
        result = execute("k_de_n", {"k": 2, "n": 3, "availability": 0.99})
        assert result.ok
        assert result.output["availability"] == pytest.approx(0.999702)

    def test_downtime_by_availability(self):
        result = execute("downtime", {"availability": 0.999})
        assert result.ok
        assert result.output["downtime_hours_per_year"] == pytest.approx(8.76)

    def test_downtime_by_nines(self):
        result = execute("downtime", {"nines": 4})
        assert result.ok
        assert result.output["downtime_minutes_per_year"] == pytest.approx(52.56)

    def test_operation_name_is_case_and_space_insensitive(self):
        assert execute("  SERIE ", {"availabilities": [0.9]}).ok

    @pytest.mark.parametrize(
        "operation, params, expected_message",
        [
            ("multiplicar", {"availabilities": [0.9]}, "no soportada"),
            (None, {}, "no soportada"),
            ("serie", {}, "availabilities"),
            ("serie", None, "diccionario"),
            ("serie", {"availabilities": [99.9]}, "divídelo entre 100"),
            ("k_de_n", {"k": 5, "n": 3, "availability": 0.9}, "1 <= k <= n"),
            ("k_de_n", {"k": 2, "availability": 0.9}, "'n'"),
            ("downtime", {}, "'availability' o 'nines'"),
        ],
    )
    def test_invalid_requests_return_error_without_raising(
        self, operation, params, expected_message
    ):
        result = execute(operation, params)
        assert result.ok is False
        assert result.output == {}
        assert expected_message in result.error

    def test_result_is_immutable_and_serializable(self):
        params = {"availabilities": [0.9, 0.9]}
        result = execute("serie", params)
        with pytest.raises(AttributeError):
            result.ok = False  # dataclass(frozen=True)
        as_dict = result.to_dict()
        assert as_dict["inputs"] == params
        assert as_dict["inputs"] is not params  # copia, no la misma referencia
