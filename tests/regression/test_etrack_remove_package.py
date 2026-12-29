"""eTrack must leave the details page when its package is removed."""
from dart_source import argument, read


def test_the_page_closes_without_waiting_for_the_delete():
    source = read("etrack/lib/features/tracking/screens/tracking_detail_screen.dart")
    handler = argument(source, "onSelected")
    confirmed = handler[handler.index("if (confirm == true"):]
    # The delete swaps this view for "Not Found" before its future completes,
    # so a pop that waits for it and needs this context never runs.
    assert "Navigator.pop(context)" in confirmed
    assert confirmed.index("Navigator.pop(context)") < confirmed.index("removeTracking(")
