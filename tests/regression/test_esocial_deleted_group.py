"""eSocial must handle a group that is deleted while it is open."""
import re

from dart_source import method, read, squash


SERVICE = "esocial/lib/features/social/services/group_service.dart"


def test_a_deleted_group_is_null_instead_of_an_error():
    body = method(read(SERVICE), "getGroupStream")
    if "doc.data()!" in body:
        assert re.search(r"doc\.exists \?|if \(!?doc\.exists\)", body[:body.index("doc.data()!")])
    assert "null" in body


def test_the_stream_type_allows_null():
    assert "Stream<GroupModel?> getGroupStream(" in squash(read(SERVICE))
