"""Deterministic formula evaluation and answer matching. No model does arithmetic."""

import ast
import operator
from decimal import Decimal

from .models import Concept, Unit, from_base

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
_MAX_EXPONENT = 10
# Filings print these as negative cash flows; formulas expect the amount.
_OUTFLOWS = {Concept.CAPEX, Concept.DIVIDENDS_PAID}


class FormulaError(Exception):
    """The formula is not allowed or cannot be computed."""


def evaluate(formula: str, values: dict[str, Decimal]) -> Decimal:
    """Evaluate + - * / ** over names and numbers. The formula is model output."""

    def walk(node: ast.expr) -> Decimal:
        match node:
            case ast.Constant(value=int() | float() as number) if not isinstance(number, bool):
                return Decimal(str(number))
            case ast.Name(id=name):
                return values[name]
            case ast.UnaryOp(op=ast.USub(), operand=operand):
                return -walk(operand)
            case ast.BinOp(left=left, op=op, right=right) if type(op) in _OPERATORS:
                a, b = walk(left), walk(right)
                if isinstance(op, ast.Pow) and abs(b) > _MAX_EXPONENT:
                    raise FormulaError(f"exponent {b} is too large")
                return _OPERATORS[type(op)](a, b)
        raise FormulaError(f"not allowed in a formula: {type(node).__name__}")

    try:
        result = walk(ast.parse(formula, mode="eval").body)
    except (ArithmeticError, KeyError, SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        raise FormulaError(f"cannot evaluate {formula[:80]!r}: {exc!r}") from exc
    if not result.is_finite():  # a literal such as 1e999 reaches here as Infinity
        raise FormulaError(f"{formula[:80]!r} does not give a finite number")
    return result


def solve(formula: str, base_values: dict[str, Decimal], answer_unit: Unit) -> Decimal:
    """Evaluate over base-unit values and express the result in the answer's unit."""
    inputs = {
        key: abs(value) if key.rsplit("_", 1)[0] in _OUTFLOWS else value
        for key, value in base_values.items()
    }
    return from_base(evaluate(formula, inputs), answer_unit)


def parse_answer(text: str) -> tuple[Decimal, int]:
    """Read a FinanceBench numeric answer such as '$1577.00' or '1.9%'."""
    value = Decimal(text.strip().replace("$", "").replace("%", "").replace(",", ""))
    return value, max(0, -value.as_tuple().exponent)


def answer_matches(predicted: Decimal | None, truth: str) -> bool:
    """Within 0.5% of the answer or within its printed rounding, whichever is looser."""
    if predicted is None:
        return False
    value, decimals = parse_answer(truth)
    tolerance = max(abs(value) * Decimal("0.005"), Decimal(5).scaleb(-decimals - 1))
    return abs(predicted - value) <= tolerance
