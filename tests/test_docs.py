"""Regression tests — the developer documentation stays true to the code (CLAUDE.md: ARCHITECTURE.md is updated with
every change of structure). They fail when:
- a module of src/ or a test file is not named in ARCHITECTURE.md (added and not documented);
- a module, a symbol or a method named in its tables is not in the code any more (renamed or removed);
- a section of main.py ("# ---- name") is not in the map of main.py, or the map names a section that is gone."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DOC = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
MODULES = sorted(p.relative_to(SRC).as_posix() for p in SRC.rglob("*.py")
                 if "__pycache__" not in p.parts and p.name not in ("__init__.py", "__main__.py")
                 or p.relative_to(SRC).as_posix() == "modernsheet/formats/__init__.py")
IDENT = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`")
APP_FILES = ["main.py", "file_ops.py", "full_view.py", "look_panel.py", "setlist_view.py"]


def section(title: str) -> str:
    """The text of the section of ARCHITECTURE.md whose heading starts with `title`, up to the next heading of its level."""
    m = re.search(rf"(?m)^(#+) {re.escape(title)}.*$", DOC)
    assert m, title
    level = len(m.group(1))
    end = re.compile(rf"(?m)^#{{1,{level}}} ").search(DOC, m.end())
    return DOC[m.end():end.start() if end else len(DOC)]


def module_file(name: str) -> Path | None:
    """The file of a module as the tables name it (`layout.py`, `formats/v1.py`, `main.py`)."""
    for base in (SRC / "modernsheet", SRC):
        if (base / name).is_file():
            return base / name
    return None


def table_rows(text: str):
    for line in text.splitlines():
        if line.startswith("| `") and ".py`" in line.split("|")[1]:
            cells = [c.strip() for c in line.strip("|").split("|")]
            yield cells[0].strip("`").split("` / `")[0], " | ".join(cells[1:])


@pytest.mark.parametrize("module", MODULES)
def test_architecture_names_every_module(module):
    name = module.removeprefix("modernsheet/")
    assert f"`{name}`" in DOC or f"`{module}`" in DOC or f"`{Path(name).name}`" in DOC, \
        f"{module} is not in ARCHITECTURE.md: add it (what it does, its key symbols)"


def test_architecture_names_every_test_file():
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        assert f"`{path.name}`" in DOC, f"{path.name} is not in ARCHITECTURE.md §7"


def test_engine_tables_name_symbols_that_exist():
    """Every `symbol` in the rows of the engine's tables (§3) is still in its module."""
    missing = []
    for name, rest in table_rows(section("3. Il motore")):
        path = module_file(name)
        if path is None:
            missing.append(f"{name}: no such module")
            continue
        code = path.read_text(encoding="utf-8")
        for sym in IDENT.findall(rest):
            if not re.search(rf"\b{re.escape(sym)}\b", code):
                missing.append(f"{name}: {sym}")
    assert not missing, "ARCHITECTURE.md names what is not in the code (update it): " + ", ".join(missing)


def test_app_tables_name_files_and_methods_that_exist():
    """The files of §5.3 exist, and every method named in the map of main.py (§5.2) is still in the app."""
    for name, _ in table_rows(section("5.3")):
        assert module_file(name), f"ARCHITECTURE.md §5.3: {name} is not in src/"
    code = "\n".join((SRC / f).read_text(encoding="utf-8") for f in APP_FILES)
    rows = [ln for ln in section("5.2").splitlines() if ln.startswith("| *") or ln.startswith("| (")]
    missing = [sym for ln in rows for sym in IDENT.findall(ln.split("|")[2])
               if not re.search(rf"(def|class) {re.escape(sym)}\b|\b{re.escape(sym)} =", code)]
    assert not missing, "ARCHITECTURE.md §5.2 names methods that are gone (update it): " + ", ".join(missing)


def test_main_sections_match_the_map():
    """Each "# ---- name" section of main.py is a row of the map (§5.2), and each row of the map is a section."""
    heads = [re.split(r"[:,(]", m.group(1))[0].strip()
             for m in re.finditer(r"(?m)^    # ---- (.*)$", (SRC / "main.py").read_text(encoding="utf-8"))]
    table = section("5.2")
    rows = re.findall(r"(?m)^\| \*([^*]+)\*", table)
    assert [h for h in heads if f"*{h}*" not in table] == [], "main.py sections missing from ARCHITECTURE.md §5.2"
    assert [r for r in rows if r not in heads] == [], "ARCHITECTURE.md §5.2 names sections main.py has no more"
