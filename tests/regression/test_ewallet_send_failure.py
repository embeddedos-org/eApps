"""eWallet must say so when a transfer fails."""
import re

from dart_source import method, read


def test_a_failed_transfer_shows_a_message():
    body = method(read("ewallet/lib/features/wallet/screens/send_money_screen.dart"), "_handleSend")
    after_send = body[body.index("final success = await"):]
    failure = re.search(r"\} else(?: if \(mounted\))? \{(.*)", after_send)
    assert failure, "nothing handles success == false"
    assert "showSnackBar(" in failure[1]
    assert "context.pop()" not in failure[1]
