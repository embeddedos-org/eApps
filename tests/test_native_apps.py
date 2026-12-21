"""
Cross-platform test suite for all 46 EoS native LVGL apps.
Tests: source structure, CMake build, lifecycle API, LVGL widget compliance,
       state machine, input handlers, app metadata.
"""
import glob, os, re, shutil, subprocess, pytest

REPO_DIR = os.path.join(os.path.dirname(__file__), "..")
APPS_DIR = os.path.join(REPO_DIR, "apps")
ALL_APPS = sorted([d for d in os.listdir(APPS_DIR)
                   if os.path.isdir(os.path.join(APPS_DIR, d))])

REQUIRED_LIFECYCLE = ["_init", "_deinit", "_on_show", "_on_hide"]
# Designated-initializer fields, matched as `.field =` with any spacing
# (`.id="etrack"` and `.id = "ebot"` are both valid C).
REQUIRED_INFO_FIELDS = ["id", "name", "icon", "description", "category", "version"]
REQUIRED_LIFECYCLE_FIELDS = ["init", "deinit", "on_show", "on_hide"]


def has_field(src, field):
    return re.search(rf"\.{field}\s*=", src) is not None


def read_categories():
    # Taken from the eapps_category_t enum itself, so a category added to
    # types.h is valid here without a second list to keep in step.
    with open(os.path.join(REPO_DIR, "core", "common", "include", "eapps", "types.h")) as f:
        types_h = f.read()
    body = re.search(r"typedef enum \{([^}]*)\} eapps_category_t;", types_h).group(1)
    return [c for c in re.findall(r"\b(EAPPS_CAT_\w+)", body) if c != "EAPPS_CAT_COUNT"]


VALID_CATEGORIES = read_categories()


def find_lvgl():
    # The LVGL tree the CMake build compiles against, in the order it is
    # looked for there: an explicit override, the extern/lvgl submodule, then
    # the copy FetchContent downloads into a build directory.
    candidates = [os.environ.get("EAPPS_LVGL_DIR", ""),
                  os.path.join(REPO_DIR, "extern", "lvgl")]
    candidates += sorted(glob.glob(os.path.join(REPO_DIR, "*", "_deps", "lvgl-src")))
    for d in candidates:
        if d and os.path.isfile(os.path.join(d, "lvgl.h")) and \
                os.path.isdir(os.path.join(d, "src")):
            return os.path.abspath(d)
    return None


LVGL_DIR = find_lvgl()
CC = os.environ.get("CC") or shutil.which("gcc") or shutil.which("cc")

def read_source(app_id):
    src = os.path.join(APPS_DIR, app_id, f"{app_id}.c")
    hdr = os.path.join(APPS_DIR, app_id, f"{app_id}.h")
    with open(src) as f: src_txt = f.read()
    with open(hdr) as f: hdr_txt = f.read()
    return src_txt, hdr_txt

@pytest.mark.parametrize("app_id", ALL_APPS)
class TestNativeAppStructure:
    def test_source_file_exists(self, app_id):
        assert os.path.exists(os.path.join(APPS_DIR, app_id, f"{app_id}.c"))

    def test_header_file_exists(self, app_id):
        assert os.path.exists(os.path.join(APPS_DIR, app_id, f"{app_id}.h"))

    def test_cmake_file_exists(self, app_id):
        assert os.path.exists(os.path.join(APPS_DIR, app_id, "CMakeLists.txt"))

    def test_header_includes_lvgl(self, app_id):
        _, hdr = read_source(app_id)
        assert "lvgl" in hdr.lower() or "lv_obj_t" in hdr

    def test_header_includes_eapps_core(self, app_id):
        _, hdr = read_source(app_id)
        assert "eapps_core" in hdr or "eapps_app_info_t" in hdr

    def test_header_exports_info(self, app_id):
        _, hdr = read_source(app_id)
        assert f"{app_id}_info" in hdr

    def test_header_exports_lifecycle(self, app_id):
        _, hdr = read_source(app_id)
        assert f"{app_id}_lifecycle" in hdr

    def test_source_has_all_lifecycle_functions(self, app_id):
        src, _ = read_source(app_id)
        for fn in REQUIRED_LIFECYCLE:
            assert f"{app_id}{fn}" in src, f"Missing {app_id}{fn}"

    def test_source_has_app_info_struct(self, app_id):
        src, _ = read_source(app_id)
        assert f"{app_id}_info" in src
        for field in REQUIRED_INFO_FIELDS:
            assert has_field(src, field), f"Missing info field .{field}"

    def test_source_has_lifecycle_struct(self, app_id):
        src, _ = read_source(app_id)
        assert f"{app_id}_lifecycle" in src
        for field in REQUIRED_LIFECYCLE_FIELDS:
            assert has_field(src, field), f"Missing lifecycle field .{field}"

    def test_source_has_valid_category(self, app_id):
        src, _ = read_source(app_id)
        assert any(cat in src for cat in VALID_CATEGORIES), \
            f"{app_id} has no valid category"

    def test_source_has_version(self, app_id):
        src, _ = read_source(app_id)
        assert re.search(r'\.version\s*=\s*"[0-9]+\.[0-9]+', src), \
            f"{app_id} missing version string"

    def test_source_no_placeholder_text(self, app_id):
        src, _ = read_source(app_id)
        bad = ["TODO", "FIXME", "coming soon", "Coming Soon", "Coming soon"]
        for b in bad:
            assert b not in src, f"{app_id} contains placeholder: {b}"

    def test_init_returns_bool(self, app_id):
        src, _ = read_source(app_id)
        # init function must return true or false
        assert "return true" in src or "return false" in src

    def test_source_uses_lvgl_api(self, app_id):
        src, _ = read_source(app_id)
        lvgl_calls = ["lv_label_create", "lv_btn_create", "lv_obj_create",
                      "lv_canvas_create", "lv_textarea_create", "lv_timer_create"]
        assert any(call in src for call in lvgl_calls), \
            f"{app_id} does not use any LVGL widget API"

    def test_source_has_spdx_license(self, app_id):
        src, _ = read_source(app_id)
        assert "SPDX-License-Identifier" in src

    def test_source_size_reasonable(self, app_id):
        path = os.path.join(APPS_DIR, app_id, f"{app_id}.c")
        size = os.path.getsize(path)
        assert size >= 300, f"{app_id}.c is too small ({size} bytes) — likely a stub"
        assert size < 500_000, f"{app_id}.c is unreasonably large"

    def test_app_id_matches_filename(self, app_id):
        src, _ = read_source(app_id)
        assert f'"{app_id}"' in src, f"{app_id}: .id field does not match directory name"


@pytest.mark.parametrize("app_id", ALL_APPS)
class TestNativeAppBuildability:
    """Test that the C source compiles in syntax-check mode against the real
    LVGL and eApps headers.

    The previous version compiled against a hand-written LVGL stub written to
    the fixed path /tmp/eapps_stubs. The stub lacked part of the API the apps
    use (lv_obj_clean, lv_pct, LV_SIZE_CONTENT, ...) and eapps/theme.h was not
    on its include path, so apps failed for reasons that were not theirs. A
    stub can only ever lag the real API, so the real headers are used instead:
    the LVGL tree the CMake build uses (extern/lvgl, or the copy FetchContent
    downloads into <build>/_deps/lvgl-src), or the one named by
    EAPPS_LVGL_DIR. Without one of those the test is skipped, not passed.
    """
    def test_c_syntax_valid(self, app_id):
        if LVGL_DIR is None:
            pytest.skip("LVGL sources not found: set EAPPS_LVGL_DIR, or configure "
                        "CMake once so FetchContent downloads them to "
                        "<build>/_deps/lvgl-src")
        if CC is None:
            pytest.skip("no C compiler found (set CC)")
        src_path = os.path.join(APPS_DIR, app_id, f"{app_id}.c")
        result = subprocess.run(
            # Same LVGL configuration as the root CMakeLists.txt: lv_conf.h is
            # extern/lv_conf.h, found through LV_CONF_INCLUDE_SIMPLE. The LVGL
            # tree comes before extern/ so that extern/'s minimal lvgl.h stub
            # does not shadow the real lvgl.h.
            [CC, "-fsyntax-only", "-std=c11", "-Wall",
             "-DLV_CONF_INCLUDE_SIMPLE=1", "-DLV_USE_DRAW_SW_COMPLEX=0",
             f"-I{LVGL_DIR}",
             f"-I{os.path.join(REPO_DIR, 'extern')}",
             f"-I{os.path.join(REPO_DIR, 'core', 'common', 'include')}",
             f"-I{os.path.join(REPO_DIR, 'core', 'ui', 'include')}",
             f"-I{os.path.join(APPS_DIR, app_id)}",
             src_path],
            capture_output=True, text=True, timeout=60
        )
        assert result.returncode == 0, \
            f"{app_id} syntax error:\n{result.stderr[:500]}"


@pytest.mark.parametrize("app_id", ALL_APPS)
class TestNativeAppMetadata:
    def test_app_name_not_empty(self, app_id):
        src, _ = read_source(app_id)
        m = re.search(r'\.name\s*=\s*"([^"]+)"', src)
        assert m and len(m.group(1)) > 0

    def test_app_icon_3_chars(self, app_id):
        src, _ = read_source(app_id)
        m = re.search(r'\.icon\s*=\s*"([^"]+)"', src)
        assert m and 2 <= len(m.group(1)) <= 6, \
            f"{app_id} icon '{m.group(1) if m else '?'}' not 2-6 chars"

    def test_app_description_meaningful(self, app_id):
        src, _ = read_source(app_id)
        m = re.search(r'\.description\s*=\s*"([^"]+)"', src)
        assert m and len(m.group(1)) >= 10, \
            f"{app_id} description too short"

    def test_version_semver(self, app_id):
        src, _ = read_source(app_id)
        assert re.search(r'\.version\s*=\s*"\d+\.\d+\.\d+"', src), \
            f"{app_id} version not semver"
