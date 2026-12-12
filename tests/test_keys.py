import requests

from . import get_library


REQUIRED = {"name", "description", "homepage", "url"}
OPTIONAL = {"logo", "tags", "deprecated"}


def test_keys():
    """Ensure that all required keys are defined.
    """
    for entry in get_library():
        keys = set(entry.keys())
        assert REQUIRED <= keys, entry.get("name")
        assert keys <= REQUIRED | OPTIONAL, entry.get("name")


def test_deprecated():
    """Ensure that a deprecated package names one in the library that
    replaces it, and that the replacement isn't deprecated too.
    """
    library = {e["name"]: e for e in get_library()}
    for entry in library.values():
        if "deprecated" not in entry:
            continue
        by = entry["deprecated"].get("by")
        assert set(entry["deprecated"]) <= {"by"}, entry["name"]
        assert by in library, f"{entry['name']}: no package named {by!r}"
        assert "deprecated" not in library[by], f"{entry['name']}: {by} is deprecated too"


def test_links():
    """Ensure that our all links are working.
    """
    for entry in get_library():
        for k in ("homepage", "url"):
            link = entry[k]
            # Follow redirects and judge the destination: the errata-ai to
            # vale-cli rename means GitHub answers 301 for every legacy entry,
            # which is a working link and not a broken one.
            r = requests.head(link, allow_redirects=True, timeout=15)
            assert r.status_code == 200, f"{entry['name']} {k}: {link} -> {r.status_code}"
