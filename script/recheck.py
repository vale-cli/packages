#!/usr/bin/env python3
"""Install every package in the library the way a project does, and load it.

Usage: recheck.py <library.json> [vale]

Each entry is listed under `Packages` in a project of its own, installed
with `vale sync`, and linted with every style it brought switched on. An
entry fails when the sync does, or when Vale stops on a rule that doesn't
load (exit 2). The names that failed are printed, and the exit status is 1
when there are any.

A pull request checks an entry when its `url` changes. A package goes on
releasing after that, so this is run on a schedule against what each
`url` serves now.
"""

import json
import pathlib
import subprocess
import sys
import tempfile

SAMPLE = "# A heading\n\nOne short sentence for the rules to read.\n"


def config(name, styles):
    return (
        "StylesPath = styles\n"
        "MinAlertLevel = suggestion\n"
        f"Packages = {name}\n\n"
        "[*.md]\n"
        f"BasedOnStyles = {', '.join(styles) or 'Vale'}\n"
    )


def check(name, vale, root):
    """Return what went wrong with one entry, or '' when nothing did."""
    project = pathlib.Path(root) / name
    project.mkdir()
    (project / "sample.md").write_text(SAMPLE)
    ini = project / ".vale.ini"

    ini.write_text(config(name, []))
    sync = subprocess.run(
        [vale, "--no-global", "sync", "--plain-progress"],
        cwd=project, capture_output=True, text=True,
    )
    if sync.returncode != 0:
        return f"sync failed: {(sync.stdout + sync.stderr).strip()}"

    installed = project / "styles"
    styles = sorted(
        p.name for p in installed.iterdir()
        if p.is_dir() and p.name != "config" and not p.name.startswith(".")
    ) if installed.is_dir() else []

    ini.write_text(config(name, styles))
    lint = subprocess.run(
        [vale, "--no-global", "--output=line", "sample.md"],
        cwd=project, capture_output=True, text=True,
    )
    if lint.returncode >= 2:
        return f"does not load: {lint.stderr.strip()}"
    return ""


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    vale = sys.argv[2] if len(sys.argv) == 3 else "vale"

    with open(sys.argv[1]) as f:
        names = [entry["name"] for entry in json.load(f)]

    failed = []
    with tempfile.TemporaryDirectory() as root:
        for name in names:
            problem = check(name, vale, root)
            print(f"{name}: {problem or 'ok'}", flush=True)
            if problem:
                failed.append(name)

    if failed:
        sys.exit(f"{len(failed)} of {len(names)} failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
