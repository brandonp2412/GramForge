#!/usr/bin/env python3
"""Remove the Reels Save and Repost buttons and the counts below them.

Each count is identified by its resource name. Its button is whatever the rail
adds immediately before it. The four factories then return null, which the
rail's child list is verified to skip.
"""
from __future__ import annotations

import argparse
import re
from itertools import pairwise
from pathlib import Path

import reels_rail
from smali_match import (
    GAP,
    REG,
    Edits,
    PatchMismatch,
    class_file,
    header,
    loads_constant,
    methods,
    one,
    resource_id,
    signature,
    stub,
)


def verify_skips_null(root: Path, builder: str, append: str, child: str) -> None:
    body = one((m for m in methods(class_file(root, builder).read_text())
                if signature(m) == (append, child, "V")), "Reels child append method")
    guard = re.search(r"if-eqz p1, :(\w+)", body)
    if (guard is None or "->add(Ljava/lang/Object;)Z" not in body[guard.end():]
            or not re.search(rf":{guard.group(1)}\s+(?:\.line \d+\s+)*return-void", body)):
        raise PatchMismatch("the Reels child list no longer skips null")


def patch(root: Path, *, check: bool = False) -> list[str]:
    path, source, owner = reels_rail.locate(root)
    if reels_rail.ACTIONS_REMOVED in source:
        raise PatchMismatch("Reels actions already removed")
    factories = {signature(m)[:2]: m for m in methods(source)
                 if header(m).startswith(".method private final ") and signature(m)[2].startswith("L")}
    # Every place the component adds one of its own children to a child list.
    added = re.compile(
        rf"invoke-direct(?:/range)? \{{[^}}\n]*\}}, {re.escape(owner)}->(?P<name>\w+)\((?P<params>[^)\n]*)\)L[^;\n]+;"
        rf"{GAP}move-result-object (?P<reg>{REG}){GAP}"
        rf"invoke-virtual \{{{REG}, (?P=reg)\}}, (?P<builder>L[^;\n]+;)->(?P<append>\w+)\((?P<child>L[^;\n]+;)\)V")
    calls = list(added.finditer(source))
    targets: dict[str, tuple[str, str]] = {}
    for label in ("Repost", "Save"):
        resource = resource_id(root, "id", f"{label.lower()}_count")
        count = one((key for key, m in factories.items() if loads_constant(m, resource)),
                    f"Reels {label} count factory")
        buttons = set()
        for before, call in pairwise(calls):
            if (call["name"], call["params"]) != count:
                continue
            if call.start() - before.end() > 500 or ".end method" in source[before.end():call.start()]:
                raise PatchMismatch(f"Reels {label} button is no longer next to its count")
            buttons.add((before["name"], before["params"]))
        button = one(buttons, f"Reels {label} button")
        component = signature(factories[button])[2] if button in factories else ""
        if not component or not re.search(rf"new-instance {REG}, {re.escape(component)}\n", factories[button]):
            raise PatchMismatch(f"Reels {label} button factory changed")
        targets[label], targets[f"{label} count"] = button, count
    if len(set(targets.values())) != 4:
        raise PatchMismatch("Reels Save and Repost factories overlap")
    lists = set()
    for label, (name, params) in targets.items():
        uses = [c for c in calls if (c["name"], c["params"]) == (name, params)]
        if not uses or source.count(f"{owner}->{name}({params})") != len(uses):
            raise PatchMismatch(f"Reels {label} is used outside the action rail")
        lists |= {(c["builder"], c["append"], c["child"]) for c in uses}
    verify_skips_null(root, *one(lists, "Reels child list"))
    edits = Edits()
    for label, key in targets.items():
        edits.replace(path, factories[key],
                      stub(factories[key], "    const/4 v0, 0x0\n\n    return-object v0", reels_rail.ACTIONS_REMOVED), f"Reels {label}")
    if not check:
        edits.commit()
    return list(targets)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without changing smali")
    args = parser.parse_args()
    try:
        labels = patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Reels actions patch incompatible with this Instagram build: {exc}\n")
    print(f"GramForge Reels actions {'verified' if args.check else 'removed'}: {', '.join(labels)}")


if __name__ == "__main__":
    main()
