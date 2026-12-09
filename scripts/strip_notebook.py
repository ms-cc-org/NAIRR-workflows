#!/usr/bin/env python3
"""Strip outputs and execution counts from notebooks before committing.

Usage:
    python scripts/strip_notebook.py                     # strip forecasting.ipynb in place
    python scripts/strip_notebook.py --check a.ipynb     # exit 1 if any notebook has outputs

Executed copies under runs/ keep their outputs on purpose; only the source
notebook is stripped. Standard library only.
"""

import json
import sys


def strip(nb):
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
        cell.get("metadata", {}).pop("execution", None)
    return nb


def main(argv):
    check = "--check" in argv
    paths = [a for a in argv if a != "--check"] or ["forecasting.ipynb"]
    dirty = []
    for path in paths:
        with open(path) as f:
            text = f.read()
        clean = json.dumps(strip(json.loads(text)), indent=1, ensure_ascii=False) + "\n"
        if clean != text:
            dirty.append(path)
            if not check:
                with open(path, "w") as f:
                    f.write(clean)
    if check and dirty:
        print("Notebook has outputs; run: python scripts/strip_notebook.py " + " ".join(dirty))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
