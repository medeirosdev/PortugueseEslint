"""PortugueseEslint — linter determinístico para português acadêmico claro."""

from portugueseeslint.config import LintConfig, get_profile
from portugueseeslint.engine import lint_file, lint_text
from portugueseeslint.models import Issue, LintReport, Severity

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "Issue",
    "LintConfig",
    "LintReport",
    "Severity",
    "get_profile",
    "lint_file",
    "lint_text",
]
