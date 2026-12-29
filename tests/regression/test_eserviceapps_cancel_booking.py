"""A cancelled eServiceApps booking must be shown as cancelled."""
from dart_source import argument, read


SCREEN = "eserviceapps/lib/features/etravel/screens/booking_detail_screen.dart"


def test_the_booking_is_read_again_after_it_is_cancelled():
    handler = argument(read(SCREEN), "onPressed", before="child: const Text('Cancel Booking')")
    write = handler.index("ref.read(travelServiceProvider).cancelBooking(")
    assert handler[:write].endswith("await "), "the write is not awaited"
    after = handler[write:]
    assert "invalidate(bookingDetailProvider(" in after
    # A WidgetRef throws once its page is closed.
    assert "ref.invalidate(" not in after
