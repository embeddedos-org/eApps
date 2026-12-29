"""eWallet must open the transaction chosen in the search."""
import re

from dart_source import method, read


def test_the_chosen_transaction_is_opened():
    source = read("ewallet/lib/features/wallet/screens/transaction_history_screen.dart")
    body = method(source, "_showSearch")
    result = re.search(r"(\w+) = await showSearch", body)
    assert result, "the value returned by showSearch is ignored"
    chosen = result[1]
    assert f"{chosen} != null" in body
    assert f"context.push('/transaction/${{{chosen}.id}}', extra: {chosen})" in body
