"""Two quick taps in eServiceApps dating must swipe one profile once."""
import re

from dart_source import argument, method, read


SOURCE = read("eserviceapps/lib/features/esocial/screens/dating_screen.dart")


def busy_flag():
    body = method(SOURCE, "_swipe")
    raised = re.search(r"setState\(\(\) => (_\w+) = true\)", body[:body.index("await ")])
    assert raised, "nothing marks a swipe as running"
    return raised[1]


def test_a_second_tap_is_ignored_while_a_swipe_runs():
    flag, body = busy_flag(), method(SOURCE, "_swipe")
    assert re.search(rf"if \([^)]*{flag}\b[^)]*\) return;", body[:body.index("setState(")])
    assert re.search(rf"finally \{{.*{flag} = false", body)


def test_both_buttons_are_off_while_a_swipe_runs():
    flag = busy_flag()
    for icon in ("Icons.close", "Icons.favorite,"):
        assert argument(SOURCE, "onPressed", before=icon).startswith(f"{flag} ? null")


def test_the_page_may_be_closed_while_waiting():
    for name in ("_swipe", "_loadProfiles"):
        body = method(SOURCE, name)
        for update in re.finditer(r"setState\(", body[body.index("await "):]):
            before = body[body.index("await "):][:update.start()]
            assert re.search(r"if \(mounted\) $|if \(!mounted\) return; $", before)
