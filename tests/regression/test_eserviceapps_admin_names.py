"""An empty name must not break a row in the eServiceApps user list."""
import re

from dart_source import argument, read, squash


def test_the_initial_is_taken_only_from_a_name_that_is_not_empty():
    source = read("eserviceapps/lib/features/admin/screens/admin_users_screen.dart")
    avatar = argument(source, "leading")
    first = re.search(r"(\w+)\[0\]", avatar)
    assert first, "[0] is read from an expression that can be an empty string"
    name = first[1]
    assert f"{name}.isNotEmpty ?" in avatar[:first.start()]
    assert re.search(rf"{name} = u\['displayName'\] \?\? ''", squash(source))
