"""Fail if an installed runtime dependency of Rinvo declares GPL or AGPL.

Reads package metadata only: it does not inspect native libraries bundled inside wheels.
"""
import re
import sys
from importlib.metadata import PackageNotFoundError, distribution

from packaging.requirements import Requirement

BANNED = re.compile(r"(?<![L])\bA?GPL|(?<!Lesser )(?<!Library )General Public License", re.I)


def walk(name: str, extras: frozenset[str], seen: dict) -> None:
    try:
        dist = distribution(name)
    except PackageNotFoundError:
        sys.exit(f"Dependency not installed: {name}")
    key = (dist.metadata["Name"].lower(), extras)
    if key in seen:
        return
    seen[key] = dist
    for line in dist.requires or []:
        need = Requirement(line)
        if not need.marker or any(need.marker.evaluate({"extra": e}) for e in extras | {""}):
            walk(need.name, frozenset(need.extras), seen)


def declared(dist) -> str:
    meta = dist.metadata
    fields = [meta.get("License-Expression") or ""]
    fields += [c for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    fields += (meta.get("License") or "").strip().splitlines()[:1]
    return "; ".join(f for f in fields if f) or "UNDECLARED"


def main() -> None:
    seen: dict = {}
    walk("rinvo", frozenset(sys.argv[1:]), seen)
    bad = []
    for dist in sorted({d.metadata["Name"]: d for d in seen.values()}.values(),
                       key=lambda d: d.metadata["Name"].lower()):
        text = declared(dist)
        print(f"{dist.metadata['Name']} {dist.version}: {text}")
        if BANNED.search(text):
            bad.append(dist.metadata["Name"])
    if bad:
        sys.exit(f"GPL/AGPL dependencies found: {', '.join(bad)}")
    print("No GPL/AGPL declared.")


if __name__ == "__main__":
    main()
