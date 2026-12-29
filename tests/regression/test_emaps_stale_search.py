"""eMaps must not show the results of an older query."""
import re

from dart_source import method, read


def test_an_answer_is_checked_against_the_text_in_the_box():
    source = read("emaps/lib/features/search/screens/search_screen.dart")
    body = method(source, "_performSearch")
    between = body[body.index("await "):body.index("_results = ")]
    assert re.search(
        r"query [!=]= _searchController\.text|_searchController\.text [!=]= query", between
    )
