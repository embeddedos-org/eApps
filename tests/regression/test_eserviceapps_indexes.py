"""eServiceApps must list the Firestore indexes its queries need."""
import json
import re

import pytest

from dart_source import ROOT, method, read


SERVICES = "eserviceapps/lib/features/esocial/services/"
INDEXES = json.loads(
    (ROOT / "mobile-apps/eserviceapps/firestore.indexes.json").read_text(encoding="utf-8")
)["indexes"]


def needed(service, name):
    """The collection and index fields for the query in a service method."""
    query = method(read(SERVICES + service), name)
    query = query[:query.index(".snapshots()")]
    collection = re.search(r"AppConstants\.(\w+)Collection", query)[1]
    fields = [(field, "CONTAINS") for field in re.findall(r"where\( ?'(\w+)', arrayContains", query)]
    for field, descending in re.findall(r"orderBy\('(\w+)', descending: (\w+)\)", query):
        fields.append((field, "DESCENDING" if descending == "true" else "ASCENDING"))
    assert len(fields) == 2
    return collection, fields


@pytest.mark.parametrize("service, name", [
    ("chat_service.dart", "getUserChats"),
    ("group_service.dart", "getUserGroups"),
    ("story_service.dart", "getActiveStories"),
])
def test_the_query_has_its_index(service, name):
    listed = [
        (index["collectionGroup"],
         [(f["fieldPath"], f.get("order") or f.get("arrayConfig")) for f in index["fields"]])
        for index in INDEXES if index["queryScope"] == "COLLECTION"
    ]
    assert needed(service, name) in listed
