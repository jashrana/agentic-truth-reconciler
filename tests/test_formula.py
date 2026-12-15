from decimal import Decimal

import pytest

from agentic_truth_reconciler.formula import (
    FormulaError,
    answer_matches,
    evaluate,
    parse_answer,
    solve,
)
from agentic_truth_reconciler.models import Unit

D = Decimal


@pytest.mark.parametrize(
    "bad",
    [
        "__import__('os')",
        "a.b",
        "f(1)",
        "a[0]",
        "'1'",
        "True",
        "9**9**9",
        "1/0",
        "(-a) ** 0.5",
        "((((a*10)**10)**10)**10)**10 ** 10",
        "missing",
        "(",
    ],
)
def test_rejects(bad):
    with pytest.raises(FormulaError):
        evaluate(bad, {"a": D(1)})


def test_arithmetic_and_cagr():
    assert evaluate("(a + b) / 2", {"a": D(1), "b": D(3)}) == 2
    assert evaluate("-a * 100", {"a": D("0.5")}) == -50
    cagr = evaluate("(b / a) ** 0.5 - 1", {"a": D(100), "b": D(121)})
    assert abs(cagr - D("0.1")) < D("1e-9")


def test_solve_uses_outflow_magnitude_and_rescales():
    values = {
        "cash_from_operations_FY2020": D(3676000000),
        "capex_FY2020": D(-461000000),
    }
    formula = "cash_from_operations_FY2020 - capex_FY2020"
    assert solve(formula, values, Unit.USD_MILLIONS) == D(3215)


def test_solve_keeps_sign_of_other_concepts():
    values = {"net_income_FY2022": D(-5), "dividends_paid_FY2022": D(-2)}
    assert solve("net_income_FY2022", values, Unit.RATIO) == -5
    assert solve("dividends_paid_FY2022", values, Unit.RATIO) == 2


@pytest.mark.parametrize(
    "text,value,decimals",
    [
        ("$1577.00", "1577.00", 2),
        ("1.9%", "1.9", 1),
        ("-0.02", "-0.02", 2),
        ("$1,577", "1577", 0),
    ],
)
def test_parse_answer(text, value, decimals):
    assert parse_answer(text) == (D(value), decimals)


@pytest.mark.parametrize(
    "predicted,truth,ok",
    [
        ("1.86", "1.9%", True),
        ("1.84", "1.9%", False),
        ("1580", "$1577.00", True),
        ("1590", "$1577.00", False),
        ("-3.7", "-3.7", True),
        ("0.005", "0.01", True),
    ],
)
def test_answer_matches(predicted, truth, ok):
    assert answer_matches(D(predicted), truth) is ok


def test_no_answer_never_matches():
    assert answer_matches(None, "1.9%") is False


def test_a_literal_too_big_for_a_float_is_not_an_answer():
    with pytest.raises(FormulaError):
        evaluate("1e999 * revenue", {"revenue": Decimal(2)})


@pytest.mark.parametrize("bad", ["-" * 20000 + "1", "(" * 300 + "1" + ")" * 300, "1" + "+1" * 200000])
def test_a_formula_that_overwhelms_the_parser_is_a_formula_error(bad):
    with pytest.raises(FormulaError):
        evaluate(bad, {})
