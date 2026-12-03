"""Bounded correction-only alignment. Cleanup deliberately keeps its own contract."""

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from local_text.cleanup import LexicalRepair, _lexical_tokens, _sentence_context, _text_span

REGION_CODEPOINT_LIMIT = 2048
REGION_TOKEN_LIMIT = 256
PASS_CELL_LIMIT = 65_536
REQUEST_CELL_LIMIT = 2_097_152
EVIDENCE_LIMIT = 64


class ComparisonLimit(RuntimeError):
    def __init__(self):
        super().__init__("comparison_limit")


@dataclass
class ComparisonBudget:
    cells: int = 0

    def claim(self, before_tokens: int, after_tokens: int) -> None:
        cells = before_tokens * after_tokens
        if (
            max(before_tokens, after_tokens) > REGION_TOKEN_LIMIT
            or cells > PASS_CELL_LIMIT
            or self.cells + cells > REQUEST_CELL_LIMIT
        ):
            raise ComparisonLimit()
        self.cells += cells


_budget: ContextVar[ComparisonBudget | None] = ContextVar("correction_budget", default=None)


@contextmanager
def comparison_work():
    """All forward, reverse and nested phrase passes share the outer request budget."""
    existing = _budget.get()
    token = _budget.set(ComparisonBudget()) if existing is None else None
    try:
        yield _budget.get()
    finally:
        if token is not None:
            _budget.reset(token)


def _edits(original, intended, budget):
    # Charge before allocating the table or executing any token-pair work.
    n, m = len(original), len(intended)
    budget.claim(n, m)
    lengths = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            lengths[i][j] = (
                1 + lengths[i + 1][j + 1]
                if original[i].canonical == intended[j].canonical
                else max(lengths[i + 1][j], lengths[i][j + 1])
            )
    matches = []
    i = j = 0
    while i < n and j < m:
        if original[i].canonical == intended[j].canonical:
            matches.append((i, j))
            i += 1
            j += 1
        elif lengths[i + 1][j] >= lengths[i][j + 1]:
            i += 1
        else:
            j += 1
    edits = []
    i = j = 0
    for next_i, next_j in [*matches, (n, m)]:
        if i != next_i or j != next_j:
            tag = "insert" if i == next_i else "delete" if j == next_j else "replace"
            edits.append((tag, i, next_i, j, next_j))
        i, j = next_i + 1, next_j + 1
    return tuple(edits)


def correction_alignment(before: str, after: str):
    """Return local tokens, ordered repairs and reverse-agreeing edit locations."""
    if max(len(before), len(after)) > REGION_CODEPOINT_LIMIT:
        raise ComparisonLimit()
    original, intended = _lexical_tokens(before), _lexical_tokens(after)
    with comparison_work() as budget:
        edits = _edits(original, intended, budget)
        reverse = {
            (tag, len(original) - i2, len(original) - i1, len(intended) - j2, len(intended) - j1)
            for tag, i1, i2, j1, j2 in _edits(original[::-1], intended[::-1], budget)
        }
    operations = {"insert": "addition", "delete": "removal", "replace": "replacement"}
    repairs = []
    for position, (tag, i1, i2, j1, j2) in enumerate(edits, start=1):
        original_span = _text_span(before, original, i1, i2)
        prepared_span = _text_span(after, intended, j1, j2)
        repairs.append(
            LexicalRepair(
                operation=operations[tag],
                original_span=original_span,
                prepared_span=prepared_span,
                context=_sentence_context(
                    before if tag == "delete" else after,
                    original_span if tag == "delete" else prepared_span,
                ),
                queue_position=position,
                inspection_reason="Review this isolated wording change.",
            )
        )
    return original, intended, edits, repairs, reverse
