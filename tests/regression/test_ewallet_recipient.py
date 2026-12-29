"""eWallet must not send money to a contact the user did not type."""
from dart_source import argument, read, squash


SCREEN = "ewallet/lib/features/wallet/screens/send_money_screen.dart"


def recipient_handler():
    source = read(SCREEN)
    return argument(source[source.index("controller: _recipientController"):], "onChanged")


def test_a_partial_name_does_not_select_a_contact():
    handler = recipient_handler()
    for loose in (".contains(", ".startsWith(", ".endsWith("):
        assert loose not in handler
    for field in ("name", "email"):
        assert f"r.{field}.toLowerCase() ==" in handler


def test_text_that_names_nobody_clears_the_choice():
    handler = recipient_handler()
    assert "if (match.isNotEmpty)" not in handler
    assert "_selectedRecipientId = match.isEmpty ? null" in handler
    assert "_selectedRecipientName = match.isEmpty ? null" in handler


def test_the_success_message_cannot_change_while_the_transfer_runs():
    source = squash(read(SCREEN))
    after_send = source[source.index("final success = await"):]
    assert "to $_selectedRecipientName" not in after_send
