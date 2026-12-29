"""An eServiceApps chat must show its newest messages."""
import re

from dart_source import method, read


def test_the_limit_keeps_the_newest_messages_oldest_first():
    body = method(read("eserviceapps/lib/features/esocial/services/chat_service.dart"), "getMessages")
    assert re.search(r"\.orderBy\('createdAt'(, descending: false)?\)", body)
    assert not re.search(r"\.limit\(", body), "limit() keeps the oldest messages"
    assert re.search(r"\.limitToLast\(\d+\)", body)
