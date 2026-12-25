"""Prompt sanitizer for ebot queries.

Validates translated queries and detects prompt injection attempts.
"""

from __future__ import annotations

from edb.auth.models import Permission
from edb.auth.rbac import RBACManager
from edb.ebot.models import TranslationResult
from edb.security.input_validation import InputValidator

# Permission each write action needs; the same ones the matching API routes require.
WRITE_ACTION_PERMISSIONS: dict[str, Permission] = {
    "insert": Permission.DB_WRITE,
    "update": Permission.DB_WRITE,
    "set": Permission.DB_WRITE,
    "delete": Permission.DB_DELETE,
    "create_table": Permission.DB_CREATE_TABLE,
    "drop_table": Permission.DB_DROP_TABLE,
}


class PromptSanitizer:
    """Sanitizes and validates ebot natural language queries and their translations."""

    def __init__(self) -> None:
        self._validator = InputValidator()
        self._rbac = RBACManager()

    def sanitize_input(self, text: str) -> tuple[str, list[str]]:
        """Sanitize user input text.

        Returns (sanitized_text, warnings).
        """
        warnings: list[str] = []

        if self._validator.check_prompt_injection(text):
            warnings.append("Potential prompt injection detected")

        if self._validator.check_sql_injection(text):
            warnings.append("Potential SQL injection in natural language query")

        sanitized = self._validator.sanitize_string(text, max_length=2000)
        return sanitized, warnings

    def validate_translation(
        self, result: TranslationResult, user_role: str = "read_only"
    ) -> TranslationResult:
        """Validate a translated query before execution.

        Checks for injection and enforces role-based restrictions.
        """
        if result.error or result.translated_query is None:
            return result

        query = result.translated_query
        warnings = self._validator.validate_query_input(query)
        if warnings:
            return TranslationResult(
                original_text=result.original_text,
                error=f"Unsafe translated query: {'; '.join(warnings)}",
            )

        action = query.get("action", "")
        required = WRITE_ACTION_PERMISSIONS.get(action)
        if required is not None and not self._rbac.has_permission(user_role, required):
            return TranslationResult(
                original_text=result.original_text,
                error=f"Permission denied: '{action}' requires '{required.value}'",
            )

        return result
