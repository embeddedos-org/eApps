"""eMaps must not call setState on a search page that was closed."""
from dart_source import argument, method, read


SCREEN = "emaps/lib/features/search/screens/search_screen.dart"


def assert_mounted_is_checked(body):
    assert "mounted" in body[body.rindex("await "):body.index("setState(")]


def test_loading_the_recent_searches():
    assert_mounted_is_checked(method(read(SCREEN), "_loadRecentSearches"))


def test_clear_all():
    handler = argument(read(SCREEN), "onPressed", before="child: const Text('Clear All')")
    assert_mounted_is_checked(handler)
