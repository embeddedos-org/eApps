"""All of an author's eServiceApps stories must be viewable."""
import re

from dart_source import read, squash


SOURCE = squash(read("eserviceapps/lib/features/esocial/screens/stories_screen.dart"))


def test_the_row_passes_every_story():
    tap = re.search(r"onTap: \(\) => \w+\(context, ref, ([^)]*)\)", SOURCE)
    assert tap[1] == "entry.value"


def test_the_viewer_has_a_page_for_each_story():
    pages = re.search(r"PageView\.builder\( itemCount: (\w+)\.length", SOURCE)
    assert pages, "the viewer shows one story only"
    assert f"{pages[1]}[index]" in SOURCE[pages.end():]


def test_each_story_is_marked_viewed_when_it_is_shown():
    handler = re.search(r"onPageChanged: (\w+)", SOURCE)
    assert handler, "only the first story is marked viewed"
    body = SOURCE[SOURCE.index(f"void {handler[1]}("):]
    assert re.search(r"\.markViewed\(\w+\[\w+\]\.id, userId\)", body)
    assert f"{handler[1]}(0);" in body
