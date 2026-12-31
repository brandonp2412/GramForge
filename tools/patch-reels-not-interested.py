#!/usr/bin/env python3
"""Turn the More button on organic Reels into one-tap Not interested.

Instagram's own menu still opens, and NotInterestedTapper picks the row while
keeping the menu transparent from its first frame, so it is never seen. The
click listener is wrapped where the component stores it, and the icon and label
go through a helper, so nothing depends on which registers happen to be free.
Sponsored Reels keep the normal More button.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import reels_rail
from smali_match import (
    GAP,
    OBJ,
    REG,
    Edits,
    PatchMismatch,
    class_file,
    helper_path,
    methods,
    one,
    require_public,
    require_public_field,
    resource_id,
    signature,
)

FUNCTION1 = "Lkotlin/jvm/functions/Function1;"
ASSETS = Path(__file__).resolve().parents[1] / "assets/smali/not-interested"
# tools/android/NotInterestedTapper.java compiled to smali, inner classes included.
TAPPER = ("NotInterestedTapper.smali", "NotInterestedTapper$Session.smali", "NotInterestedTapper$Session$1.smali")
INVOKE = "invoke(Ljava/lang/Object;)Ljava/lang/Object;"

BUTTON_SMALI = """.class public final Lcom/gramforge/ReelsMore;
.super Ljava/lang/Object;
.implements {function1}

.field private final original:{function1}

.field private final owner:{owner}


.method private constructor <init>({function1}{owner})V
    .locals 0

    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/gramforge/ReelsMore;->original:{function1}

    iput-object p2, p0, Lcom/gramforge/ReelsMore;->owner:{owner}

    return-void
.end method

.method public static wrap({function1}{owner}){function1}
    .locals 1

    new-instance v0, Lcom/gramforge/ReelsMore;

    invoke-direct {{v0, p0, p1}}, Lcom/gramforge/ReelsMore;-><init>({function1}{owner})V

    return-object v0
.end method

.method public static icon(I{media})I
    .locals 1

    iget-boolean v0, p1, {media}->{ad}:Z

    if-nez v0, :sponsored

    const p0, {icon}

    :sponsored
    return p0
.end method

.method public static label(Ljava/lang/String;{media})Ljava/lang/String;
    .locals 1

    iget-boolean v0, p1, {media}->{ad}:Z

    if-nez v0, :sponsored

    const-string p0, "Not interested"

    :sponsored
    return-object p0
.end method

.method private static view(Ljava/lang/Object;)Landroid/view/View;
    .locals 1
{views}
    const/4 v0, 0x0

    return-object v0
.end method

.method public {invoke}
    .locals 2

    iget-object v0, p0, Lcom/gramforge/ReelsMore;->owner:{owner}

    iget-object v0, v0, {owner}->{state_field}:{state}

    invoke-interface {{v0}}, {state}->{media_getter}(){media}

    move-result-object v0

    iget-boolean v0, v0, {media}->{ad}:Z

    if-nez v0, :original

    invoke-static {{p1}}, Lcom/gramforge/ReelsMore;->view(Ljava/lang/Object;)Landroid/view/View;

    move-result-object v0

    invoke-static {{v0}}, Lcom/gramforge/NotInterestedTapper;->schedule(Landroid/view/View;)V

    :original
    iget-object v0, p0, Lcom/gramforge/ReelsMore;->original:{function1}

    invoke-interface {{v0, p1}}, {function1}->{invoke}

    move-result-object v0

    return-object v0
.end method
"""
VIEW_CASE = """
    instance-of v0, p0, {event}

    if-eqz v0, :not_{index}

    check-cast p0, {event}

    invoke-virtual {{p0}}, {event}->{getter}()Landroid/view/View;

    move-result-object v0

    return-object v0

    :not_{index}"""


def writes(method: str, register: str) -> int:
    """How often an instruction stores into a register, counting wide pairs."""
    number = int(register[1:])
    total = 0
    for line in method.splitlines():
        match = re.match(rf"\s+([a-z][\w/-]*) ({REG})(?:,|$)", line)
        if match is None or re.match(r"(?:if-|[ias]put|return|throw|monitor-|packed-|sparse-|check-cast|fill-)", match[1]):
            continue
        wide = "wide" in match[1] or re.search(r"(?:-long|-double)(?:/2addr|/lit\d+)?$", match[1]) is not None
        total += match[2] == register or (wide and match[2] == f"{register[0]}{number - 1}")
    return total


def click_events(root: Path, callback: str) -> list[tuple[str, str]]:
    """Click event classes the listener accepts, with the method returning their view."""
    source = class_file(root, callback).read_text()
    found = sorted(set(re.findall(
        rf"invoke-virtual(?:/range)? \{{[^}}\n]*\}}, ({OBJ})->(\w+)\(\)Landroid/view/View;", source)))
    events = [(event, getter) for event, getter in found if event.startswith("LX/")
              and re.search(rf"check-cast {REG}, {re.escape(event)}\n", source)]
    if not events:
        raise PatchMismatch("Reels More click event changed")
    return events


def patch(root: Path, *, check: bool = False) -> list[str]:
    path, source, owner = reels_rail.locate(root)
    o = re.escape(owner)
    button_path = helper_path(root, path, "ReelsMore.smali")
    more_id = resource_id(root, "id", "clips_ufi_more_button_component")
    dots = resource_id(root, "drawable", "instagram_more_vertical_outline_44")
    factory = one((m for m in methods(source) if re.search(rf"const {REG}, {more_id}\b", m)
                   and re.search(rf"const {REG}, {dots}\b", m)), "Reels More button factory")
    name, params, returns = signature(factory)
    if FUNCTION1 not in params:
        raise PatchMismatch("Reels More button no longer takes a click listener")

    model = one(re.finditer(
        rf"iget-object ({REG}), {REG}, {o}->(?P<field>\w+):(?P<state>{OBJ}){GAP}"
        rf"invoke-interface(?:/range)? \{{\1\}}, (?P=state)->(?P<getter>\w+)\(\)(?P<media>{OBJ}){GAP}"
        rf"move-result-object (?P<reg>{REG})\n", factory), "Reels media lookup")
    media, media_reg = model["media"], model["reg"]
    # Sponsored media gets an ad-viewability tag on its More button.
    ad = one(re.finditer(
        rf"iget-boolean ({REG}), {media_reg}, {re.escape(media)}->(?P<field>\w+):Z{GAP}if-eqz \1, :\w+{GAP}"
        rf"sget-object [^\n]+{GAP}invoke-static \{{[^}}\n]*\}}, [^\n]+\)Landroid/util/SparseArray;", factory),
        "sponsored Reel check")["field"]
    if writes(factory, media_reg) != 1 or int(media_reg[1:]) > 15:
        raise PatchMismatch("Reels media is not available where the More button is drawn")

    icon = one(re.finditer(
        rf"const (?P<reg>{REG}), {dots}(?:\s+#[^\n]*)?\n\s*(?:\.line \d+\s+)*if-eqz {REG}, :(?P<label>\w+){GAP}"
        rf"const (?P=reg), 0x7f[0-9a-f]+(?:\s+#[^\n]*)?\n\s*(?:\.line \d+\s+)*:(?P=label)\n", factory),
        "Reels More icon choice")
    # The accessibility label is the only string resource passed on as a CharSequence.
    label = one(re.finditer(
        rf"invoke-static \{{[^}}\n]*\}}, L[^\n]+\)Ljava/lang/String;{GAP}move-result-object (?P<reg>{REG})\n"
        rf"(?=\s*(?:\.line \d+\s+)*invoke-static \{{{REG}, (?P=reg)\}}, L[^\n]+Ljava/lang/CharSequence;\))", factory),
        "Reels More accessibility label")
    if any(int(m["reg"][1:]) > 15 for m in (icon, label)):
        raise PatchMismatch("Reels More button registers moved out of range")

    edited = factory
    for match, kind, call, result in (
        (icon, "icon", f"I{media})I", "move-result"),
        (label, "accessibility label", f"Ljava/lang/String;{media})Ljava/lang/String;", "move-result-object"),
    ):
        hook = (f"\n    invoke-static {{{match['reg']}, {media_reg}}}, "
                f"Lcom/gramforge/ReelsMore;->{'icon' if kind == 'icon' else 'label'}({call}\n\n"
                f"    {result} {match['reg']}\n")
        if edited.count(match.group()) != 1:
            raise PatchMismatch(f"ambiguous Reels More {kind}")
        edited = edited.replace(match.group(), match.group() + hook, 1)

    # The rail builds one listener for the button and keeps it in its only Function1 field.
    listener_field = one(re.findall(rf"(?m)^\.field [^\n]*?(\w+):{re.escape(FUNCTION1)}$", source),
                         "Reels More click listener field")
    listener = one(re.finditer(
        rf"new-instance (?P<reg>{REG}), (?P<callback>{OBJ}){GAP}"
        rf"invoke-direct \{{(?P=reg), p0, {REG}\}}, (?P=callback)-><init>\(Ljava/lang/Object;I\)V\n\s*(?:\.line \d+\s+)*"
        rf"(?P<store>iput-object (?P=reg), p0, {o}->{listener_field}:{re.escape(FUNCTION1)})\n", source),
        "Reels More click listener")
    reads = [m for m in methods(source)
             if f"{owner}->{listener_field}:{FUNCTION1}" in m and "iget-object" in m]
    if not any(re.search(rf"{o}->{listener_field}:.*?{o}->{re.escape(f'{name}({params}){returns}')}", m, re.DOTALL)
               for m in reads):
        raise PatchMismatch("Reels More listener is no longer given to the More button")
    constructor = one((m for m in methods(source) if listener.group() in m), "Reels rail constructor")
    if not re.search(rf"invoke-direct \{{p0\}}, {OBJ}-><init>\(\)V", constructor.split(listener.group())[0]):
        raise PatchMismatch("Reels rail constructor changed")
    wrapped = listener.group().replace(
        listener["store"],
        f"invoke-static {{{listener['reg']}, p0}}, Lcom/gramforge/ReelsMore;->wrap({FUNCTION1}{owner}){FUNCTION1}\n\n"
        f"    move-result-object {listener['reg']}\n\n    {listener['store']}", 1)

    events = click_events(root, listener["callback"])
    require_public(root, owner, model["state"], media, *(event for event, _ in events))
    require_public_field(root, owner, model["field"], model["state"])
    require_public_field(root, media, ad, "Z")

    edits = Edits()
    edits.replace(path, factory, edited, "Reels More button")
    edits.replace(path, listener.group(), wrapped, "Reels More listener")
    edits.write(button_path, BUTTON_SMALI.format(
        function1=FUNCTION1, invoke=INVOKE, owner=owner, media=media, ad=ad,
        icon=resource_id(root, "drawable", "instagram_eye_off_pano_outline_24"),
        state=model["state"], state_field=model["field"], media_getter=model["getter"],
        views="".join(VIEW_CASE.format(event=event, getter=getter, index=i)
                      for i, (event, getter) in enumerate(events))))
    for filename in TAPPER:
        asset = ASSETS / filename
        if not asset.is_file() or f"Lcom/gramforge/{filename[:-6]};" not in asset.read_text():
            raise PatchMismatch(f"native tap helper missing: {filename}")
        edits.write(helper_path(root, path, filename), asset.read_text())
    if not check:
        edits.commit()
    return ["one-tap organic Not interested", "eye-off icon and label", "sponsored More unchanged"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without changing smali")
    args = parser.parse_args()
    try:
        labels = patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Reels Not interested patch incompatible with this Instagram build: {exc}\n")
    print(f"GramForge Reels Not interested {'verified' if args.check else 'patched'}: {', '.join(labels)}")


if __name__ == "__main__":
    main()
