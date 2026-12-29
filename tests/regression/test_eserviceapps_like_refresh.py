"""Like on the eServiceApps post page must show the new state."""
from dart_source import argument, read


def test_the_post_is_read_again_only_after_the_write():
    handler = argument(read("eserviceapps/lib/features/esocial/screens/post_detail_screen.dart"), "onLike")
    write = handler.index("ref.read(socialServiceProvider).toggleLike(")
    assert handler[:write].endswith("await "), "the write is not awaited"
    assert handler.index("invalidate(postDetailProvider(") > write


def test_the_refresh_does_not_need_the_page_to_be_open():
    handler = argument(read("eserviceapps/lib/features/esocial/screens/post_detail_screen.dart"), "onLike")
    # A WidgetRef throws once its page is closed.
    assert "ref.invalidate(" not in handler[handler.index("toggleLike("):]
