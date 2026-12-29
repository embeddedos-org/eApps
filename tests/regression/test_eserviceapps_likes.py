"""Two eServiceApps users liking a post at once must both be counted."""
import re

from dart_source import method, read


def test_a_like_changes_only_that_users_entry():
    body = method(read("eserviceapps/lib/features/esocial/services/social_service.dart"), "toggleLike")
    written = body[body.index(".update("):]
    assert not re.search(r"'likes': likes\b(?!\.)", written), "the whole list is written back"
    assert "FieldValue.arrayUnion([userId])" in written
    assert "FieldValue.arrayRemove([userId])" in written
