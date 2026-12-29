"""shared/README.md: the files and the imports it shows exist."""

import re
from pathlib import Path

SHARED = Path(__file__).resolve().parent.parent.parent / "shared"
README = (SHARED / "README.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"```(\w*)\n(.*?)```", README, re.S)


def test_the_tree_lists_the_files_that_exist():
    tree = next(text for lang, text in BLOCKS if text.startswith("shared/"))
    listed = set(re.findall(r"[\w.]+\.\w+|\w+/", tree)) - {"shared/"}
    real = {p.name + ("/" if p.is_dir() else "")
            for p in SHARED.rglob("*") if p.name not in ("README.md", ".DS_Store")}
    assert listed == real


def test_every_import_names_a_module_and_an_export_that_exist():
    code = "".join(text for lang, text in BLOCKS if lang == "js")
    imports = re.findall(r"import (?:(\w+)|\{([^}]*)\}) from '([^']*)'", code)
    assert imports
    for default, names, path in imports:
        assert path.startswith("./shared/"), path
        source = (SHARED.parent / path).read_text(encoding="utf-8")
        if default:
            assert "export default" in source, path
        for name in filter(None, (n.strip() for n in names.split(","))):
            assert re.search(rf"export (?:class|function|const) {name}\b", source), (path, name)
