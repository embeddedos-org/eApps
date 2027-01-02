"""Tests for scripts/validate_apps.py beyond tests/test_app_metadata.py:
the command line (exit codes, output, explicit paths), load_registry()'s
error paths, how validate() copes with a registry it cannot load, entries
that are not objects, and several violations in one catalogue.

Every catalogue and registry here is written to a temporary directory; the
repository's data/apps.json is only read.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "validate_apps.py"
sys.path.insert(0, str(REPO / "scripts"))

import validate_apps  # noqa: E402
from validate_apps import load_registry, validate  # noqa: E402

REGISTRY = {"capabilities": {"files.read": {"description": "read files"},
                             "net": {"description": "network"}}}


def app(**over):
    a = {"id": "my-app", "name": "My App", "category": "c1",
         "version": "1.2.3", "platform": ["web"], "tags": ["t"]}
    a.update(over)
    return a


def doc(apps=None, **over):
    apps = [app()] if apps is None else apps
    d = {"meta": {"total_apps": len(apps), "version": "1.0.0"},
         "categories": [{"id": "c1", "name": "Cat"}],
         "apps": apps}
    d.update(over)
    return d


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def run_cli(*args, cwd=REPO):
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(SCRIPT), *map(str, args)],
        capture_output=True, text=True, timeout=60, cwd=str(cwd),
        encoding="utf-8", errors="replace",
    )


# ── load_registry ───────────────────────────────────────────────────────────

def test_load_registry_returns_the_capabilities_object(tmp_path):
    p = write_json(tmp_path / "reg.json", REGISTRY)
    assert load_registry(p) == REGISTRY["capabilities"]
    assert load_registry(str(p)) == REGISTRY["capabilities"]


@pytest.mark.parametrize("content", [{}, {"capabilities": []},
                                     {"capabilities": "files.read"},
                                     {"capabilities": None}])
def test_load_registry_rejects_a_registry_without_a_capabilities_object(tmp_path, content):
    p = write_json(tmp_path / "reg.json", content)
    with pytest.raises(ValueError, match="capabilities"):
        load_registry(p)


def test_load_registry_missing_file_raises_oserror(tmp_path):
    with pytest.raises(OSError):
        load_registry(tmp_path / "nope.json")


def test_default_registry_path_points_at_the_repository_schema():
    p = validate_apps.default_registry_path()
    assert p == REPO / "schemas" / "ai-capabilities.registry.json"
    assert p.is_file()


# ── validate() ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("top", [[], "apps", 3, None])
def test_top_level_that_is_not_an_object(top):
    assert validate(top, registry={}) == ["top level must be an object"]


def test_unloadable_registry_is_reported_and_capabilities_fail_closed(monkeypatch):
    def boom(path=None):
        raise OSError("disk on fire")
    monkeypatch.setattr(validate_apps, "load_registry", boom)
    errs = validate(doc([app(ai_capabilities={"files.read": "read"})]))
    assert any("could not load ai-capabilities registry" in e and "disk on fire" in e
               for e in errs), errs
    # With no registry every capability name is unknown.
    assert any("unknown ai_capability 'files.read'" in e for e in errs), errs


def test_non_object_entries_are_reported_and_skipped():
    d = doc([app(), "not-an-app", 7], categories=[{"id": "c1", "name": "Cat"}, ["x"]])
    errs = validate(d, registry={})
    assert "apps[1] must be an object" in errs
    assert "apps[2] must be an object" in errs
    assert "categories[1] must be an object" in errs
    assert len(errs) == 3, errs


def test_category_missing_id_and_name():
    errs = validate(doc(categories=[{"id": "c1", "name": "Cat"}, {}]), registry={})
    assert "categories[1] missing id" in errs
    assert "categories[1] missing name" in errs


def test_app_missing_category():
    a = app()
    del a["category"]
    assert validate(doc([a]), registry={}) == ["apps[0] (my-app) missing category"]


def test_every_violation_in_a_catalogue_is_reported():
    d = doc([app(id="Bad_ID"), app(id="x", version="1.0"), app(id="y", test_status="ok"),
             app(id="z", category="nowhere")])
    d["meta"]["total_apps"] = 9
    errs = validate(d, registry={})
    assert errs == [
        "apps[0] id 'Bad_ID' must be lowercase slug",
        "apps[1] (x) bad version '1.0'",
        "apps[2] (y) bad test_status 'ok'",
        "apps[3] (z) unknown category 'nowhere'",
        "meta.total_apps=9 != actual 4 apps",
    ]


def test_duplicate_id_reported_once_per_extra_copy():
    errs = validate(doc([app(), app(), app()]), registry={})
    assert errs.count("duplicate app id: 'my-app'") == 2


def test_ai_capability_with_bad_name_and_bad_level_reports_both():
    errs = validate(doc([app(ai_capabilities={"Files.Read": "admin"})]),
                    registry=REGISTRY["capabilities"])
    assert errs == [
        "apps[0] (my-app) bad ai_capability name 'Files.Read'",
        "apps[0] (my-app) bad ai_capability level 'admin' for 'Files.Read'",
    ]


@pytest.mark.parametrize("level", ["none", "read", "write", "readwrite"])
def test_every_documented_ai_capability_level_is_accepted(level):
    errs = validate(doc([app(ai_capabilities={"net": level})]),
                    registry=REGISTRY["capabilities"])
    assert errs == []


def test_ai_capabilities_that_is_not_an_object():
    errs = validate(doc([app(ai_capabilities=["net"])]),
                    registry=REGISTRY["capabilities"])
    assert errs == ["apps[0] (my-app) ai_capabilities must be an object"]


def test_unicode_names_are_accepted():
    errs = validate(doc([app(name="Café ☕ 日本語")],
                        categories=[{"id": "c1", "name": "Catégorie"}]),
                    registry={})
    assert errs == []


def test_validate_does_not_modify_its_input():
    d = doc([app(ai_capabilities={"net": "read"})])
    before = json.dumps(d, sort_keys=True)
    validate(d, registry=REGISTRY["capabilities"])
    assert json.dumps(d, sort_keys=True) == before


# ── command line ────────────────────────────────────────────────────────────

def test_cli_valid_catalogue_exits_zero_with_summary(tmp_path):
    cat = write_json(tmp_path / "apps.json", doc([app(), app(id="other")]))
    reg = write_json(tmp_path / "reg.json", REGISTRY)
    r = run_cli(cat, reg)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.strip() == f"OK: {cat} — 2 apps, 1 categories valid"


def test_cli_invalid_catalogue_exits_one_and_lists_violations(tmp_path):
    d = doc([app(id="Bad"), app(id="ok", version="x")])
    cat = write_json(tmp_path / "apps.json", d)
    reg = write_json(tmp_path / "reg.json", REGISTRY)
    r = run_cli(cat, reg)
    assert r.returncode == 1
    lines = r.stdout.splitlines()
    assert lines[0] == f"2 violation(s) in {cat}:"
    assert lines[1:] == ["  - apps[0] id 'Bad' must be lowercase slug",
                         "  - apps[1] (ok) bad version 'x'"]


def test_cli_uses_the_explicit_registry(tmp_path):
    d = doc([app(ai_capabilities={"custom.cap": "read"})])
    cat = write_json(tmp_path / "apps.json", d)
    narrow = write_json(tmp_path / "narrow.json", REGISTRY)
    wide = write_json(tmp_path / "wide.json",
                      {"capabilities": {"custom.cap": {"description": "x"}}})
    assert run_cli(cat, narrow).returncode == 1
    assert run_cli(cat, wide).returncode == 0


def test_cli_bad_registry_exits_one_without_checking_catalogue(tmp_path):
    cat = write_json(tmp_path / "apps.json", doc())
    reg = write_json(tmp_path / "reg.json", {"nope": 1})
    r = run_cli(cat, reg)
    assert r.returncode == 1
    assert r.stdout.startswith("registry error:")
    assert "capabilities" in r.stdout
    assert "OK:" not in r.stdout


def test_cli_missing_registry_exits_one(tmp_path):
    cat = write_json(tmp_path / "apps.json", doc())
    r = run_cli(cat, tmp_path / "missing.json")
    assert r.returncode == 1
    assert r.stdout.startswith("registry error:")


def test_main_returns_status_instead_of_exiting(tmp_path, capsys):
    cat = write_json(tmp_path / "apps.json", doc())
    reg = write_json(tmp_path / "reg.json", REGISTRY)
    assert validate_apps.main(str(cat), str(reg)) == 0
    bad = write_json(tmp_path / "bad.json", doc([app(id="BAD")]))
    assert validate_apps.main(str(bad), str(reg)) == 1
    out = capsys.readouterr().out
    assert "1 violation(s)" in out


def test_cli_on_the_repository_catalogue_passes_and_leaves_it_untouched():
    catalogue = REPO / "data" / "apps.json"
    before = catalogue.read_bytes()
    r = run_cli(catalogue)
    assert r.returncode == 0, r.stdout + r.stderr
    n = len(json.loads(before.decode("utf-8"))["apps"])
    assert f"{n} apps" in r.stdout
    assert catalogue.read_bytes() == before


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
