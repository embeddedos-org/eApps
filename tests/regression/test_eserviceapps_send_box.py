"""Sending in eServiceApps must not erase later typing or send twice."""
import pytest

from dart_source import method, read


SCREENS = "eserviceapps/lib/features/esocial/screens/"
SENDERS = [
    ("chat_screen.dart", "_send", "_controller"),
    ("group_detail_screen.dart", "_createPost", "_postController"),
    ("post_detail_screen.dart", "_addComment", "_commentController"),
]


@pytest.mark.parametrize("screen, name, box", SENDERS)
def test_the_box_is_emptied_before_the_write(screen, name, box):
    body = method(read(SCREENS + screen), name)
    assert body.count(f"{box}.clear()") == 1
    assert body.index(f"{box}.clear()") < body.index("await ")


@pytest.mark.parametrize("screen, name, box", SENDERS)
def test_a_failed_write_gives_the_text_back(screen, name, box):
    body = method(read(SCREENS + screen), name)
    assert "catch (" in body, "a failed write loses the text"
    failure = body[body.index("catch ("):]
    restore = failure.index(f"{box}.text = ")
    assert "mounted" in failure[:restore]
    assert f"if ({box}.text.isEmpty)" in failure[:restore]
    assert "showSnackBar(" in failure
