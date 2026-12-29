"""eServiceApps must charge the fare it quoted."""
import re

from dart_source import method, read, squash


SCREEN = "eserviceapps/lib/features/eride/screens/ride_booking_screen.dart"


def test_the_quote_and_the_booking_use_one_distance():
    source = squash(read(SCREEN))
    distances = re.findall(r"calculateFare\(\w+, ([^()]+)\)", source)
    distances += re.findall(r"estimateTime\(([^()]+)\)", source)
    distances += re.findall(r" distance: ([^,]+),", source)
    assert len(distances) == 5
    assert len(set(distances)) == 1, distances


def test_the_distance_does_not_come_from_the_clock():
    assert "DateTime.now()" not in method(read(SCREEN), "_bookRide")
