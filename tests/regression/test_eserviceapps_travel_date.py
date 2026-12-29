"""The date picked in the eServiceApps travel search must be shown."""
import re

from dart_source import read, squash


SOURCE = squash(read("eserviceapps/lib/features/etravel/screens/travel_home_screen.dart"))


def test_the_picked_date_reaches_the_field():
    picked = re.search(r"(\w+) = await showDatePicker\(", SOURCE)
    assert picked, "the value returned by showDatePicker is ignored"
    shown = re.search(rf"(\w+)\.text = [^;]*\b{picked[1]}\b[^;]*;", SOURCE[picked.end():])
    assert shown, "the picked date is not shown"
    controller = shown[1]
    assert re.search(rf"TextField\( controller: {controller}, readOnly: true", SOURCE)
    assert f"{controller}.dispose()" in SOURCE
