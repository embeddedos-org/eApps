"""docs/site: no analytics script with the placeholder ID from the documentation."""

import re
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent.parent / "docs" / "site"


def test_no_placeholder_measurement_id():
    pages = list(SITE.rglob("*.html"))
    assert pages
    for page in pages:
        assert not re.search(r"\b(?:G|UA|GTM)-X{4,}", page.read_text(encoding="utf-8")), page.name
