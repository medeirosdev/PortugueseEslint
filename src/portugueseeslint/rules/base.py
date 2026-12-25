"""Base rule protocol and helper utilities."""

from __future__ import annotations

from abc import ABC, abstractmethod

from portugueseeslint.config import LintConfig
from portugueseeslint.models import CodeInventory, Document, Issue, RuleMeta, Severity


class BaseRule(ABC):
    meta: RuleMeta

    @abstractmethod
    def check(
        self,
        doc: Document,
        config: LintConfig,
        severity: Severity,
        code_inventory: CodeInventory | None = None,
    ) -> list[Issue]:
        """Inspect a parsed Document and return any detected Issues."""


def make_excerpt(text: str, max_len: int = 88) -> str:
    clean = " ".join(text.replace("MATHTOKEN", "[fórmula]").split())
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 3].rstrip() + "..."
