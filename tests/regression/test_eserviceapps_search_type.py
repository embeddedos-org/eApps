"""An eServiceApps travel search must use the selected tab."""
import re

from dart_source import method, read


SCREENS = "eserviceapps/lib/features/etravel/screens/"


def test_the_tab_passes_its_type():
    tab = method(read(SCREENS + "travel_home_screen.dart"), "_SearchTab")
    assert re.search(r"context\.push\(\s*'/travel/search', extra: (widget\.)?type\b", tab)


def test_the_results_use_the_type_they_are_given():
    body = method(read(SCREENS + "search_results_screen.dart"), "build")
    search = body[body.index(".searchTransport("):]
    used = re.search(r"\btype: ([\w.]+)", search)[1]
    assert not used.startswith("BookingType."), "the type is fixed"
    before = body[:body.index(".searchTransport(")]
    assert re.search(rf"{used} = [^;]*BookingType\.train;", before), "no default type"
    assert "GoRouterState.of(context).extra" in before
