#!/usr/bin/env python3
"""Replace the organic Reels More button with immediate Not interested.

Reuses Instagram's own ClipsNotInterestedButtonComponent for the icon and
Instagram's *organic More > Not interested* handler for the action. Tapping
the button acts immediately, with no custom confirmation or reasons sheet.
Sponsored media keep their native More menu.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path


class PatchMismatch(Exception):
    pass


METHOD_RE = re.compile(r"(?ms)^\.method [^\n]+\n.*?^\.end method")
REELS_OWNER = "LX/09LB;"
REELS_METHOD = "A0F(LX/1Bjl;Ljava/lang/Integer;JJ)LX/04BN;"
REELS_NEW_METHOD = "A0F(LX/1Bjl;Ljava/lang/Integer;JJ)LX/05x0;"
NATIVE_ACTION_MARKER = "android_purge_26_q3_NotInterestedActionHandler_handleNotInterestedButtonTapped"


def only_path(root: Path, class_name: str) -> Path:
    matches = list(root.glob(f"smali*/X/{class_name}.smali"))
    if len(matches) != 1:
        raise PatchMismatch(f"expected one {class_name} class, found {len(matches)}")
    return matches[0]


def only_method(source: str, signature: str) -> str:
    matches = [m.group() for m in METHOD_RE.finditer(source)
               if m.group().splitlines()[0].endswith(signature)]
    if len(matches) != 1:
        raise PatchMismatch(f"expected one method {signature}, found {len(matches)}")
    return matches[0]


ORGANIC_FACTORY = """.method private final gramForgeNotInterested(JJ)LX/05x0;
    .locals 8
    iget-object v0, p0, LX/09LB;->A03:LX/0Nwj;
    invoke-interface {v0}, LX/0Nwj;->CgY()LX/04Pd;
    move-result-object v1
    if-eqz v1, :none
    invoke-interface {v0}, LX/0Nwj;->Cga()LX/05C5;
    move-result-object v2
    if-eqz v2, :none
    new-instance v3, LX/09MD;
    invoke-direct {v3}, Ljava/lang/Object;-><init>()V
    iput-object v1, v3, LX/09MD;->A00:LX/04Pd;
    iput-object v2, v3, LX/09MD;->A01:LX/05C5;
    iget-object v4, p0, LX/09LB;->A02:LX/0Nzl;
    invoke-interface {v4}, LX/0Nnz;->CxV()LX/03RU;
    move-result-object v4
    iget-object v5, p0, LX/09LB;->A00:Lcom/instagram/common/session/UserSession;
    new-instance v0, LX/0SgP;
    move-object v1, v5
    move-object v2, v3
    move-object v3, v4
    move-wide v4, p1
    move-wide v6, p3
    invoke-direct/range {v0 .. v7}, LX/0SgP;-><init>(Lcom/instagram/common/session/UserSession;LX/09MD;LX/03RU;JJ)V
    iput-object p0, v0, LX/0SgP;->gramForgeOwner:LX/09LB;
    return-object v0
    :none
    const/4 v0, 0x0
    return-object v0
.end method"""

# This is the same action used by the *organic overflow menu* in Instagram
# 454: 0kpo(3) -> 04RT.A0F -> 04RW.AWI -> 04RW.A0b(NOT_INTERESTED).
# The native standalone UFI Not interested component has a different callback
# that opens an extra "why?" sheet, so we intentionally do not use it.
ORIGINAL_MORE_ACTION = """.method public final gramForgeSelectNotInterested(LX/09MD;)V
    .locals 5
    iget-object v0, p0, LX/09LB;->A02:LX/0Nzl;
    invoke-interface {v0}, LX/0Nnc;->DyW()LX/03QK;
    move-result-object v0
    iget-object v0, v0, LX/03QK;->A0U:Lkotlin/jvm/functions/Function3;
    instance-of v1, v0, LX/0D33;
    if-eqz v1, :done
    check-cast v0, LX/0D33;
    iget-object v0, v0, LX/00Y9;->receiver:Ljava/lang/Object;
    instance-of v1, v0, LX/04ST;
    if-eqz v1, :done
    check-cast v0, LX/04ST;
    iget-object v0, v0, LX/04ST;->A00:Lkotlin/jvm/functions/Function3;
    instance-of v1, v0, LX/0kpo;
    if-eqz v1, :done
    check-cast v0, LX/0kpo;
    iget-object v0, v0, LX/0kpo;->A00:Ljava/lang/Object;
    instance-of v1, v0, LX/04QS;
    if-eqz v1, :done
    check-cast v0, LX/04QS;
    iget-object v0, v0, LX/04QS;->A0Z:LX/0OVA;
    invoke-interface {v0}, LX/0OVA;->getValue()Ljava/lang/Object;
    move-result-object v0
    check-cast v0, LX/04RT;
    iget-object v0, v0, LX/04RT;->A0F:LX/04RW;
    iget-object v1, p1, LX/09MD;->A00:LX/04Pd;
    iget-object v2, p1, LX/09MD;->A01:LX/05C5;
    iget-object v3, v1, LX/04Pd;->A0g:Lcom/instagram/feed/media/Media;
    if-eqz v3, :done
    const-string v4, "simplified_overflow_menu"
    invoke-virtual/range {v0 .. v4}, LX/04RW;->AWI(LX/04Pd;LX/05C5;Lcom/instagram/feed/media/Media;Ljava/lang/String;)V
    sget-object v1, Lcom/instagram/feed/media/mediaoption/MediaOption$Option;->NOT_INTERESTED:Lcom/instagram/feed/media/mediaoption/MediaOption$Option;
    invoke-virtual {v0, v1}, LX/04RW;->A0b(Lcom/instagram/feed/media/mediaoption/MediaOption$Option;)V
    :done
    return-void
.end method"""

DIRECT_WRAPPER = """.method public static A04(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .locals 1
    invoke-static {p0, p1}, LX/0D9G;->gramForgePerformOverflowNotInterested(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    move-result-object v0
    return-object v0
.end method"""

DISPATCH_MORE_ACTION = """.method public static gramForgePerformOverflowNotInterested(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .locals 3
    move-object v0, p0
    check-cast v0, LX/0D9G;
    iget-object v0, v0, LX/0D9G;->A01:Ljava/lang/Object;
    check-cast v0, LX/0SgP;
    iget-object v1, v0, LX/0SgP;->gramForgeOwner:LX/09LB;
    if-eqz v1, :original
    iget-object v2, v0, LX/0SgP;->A01:LX/09MD;
    invoke-virtual {v1, v2}, LX/09LB;->gramForgeSelectNotInterested(LX/09MD;)V
    goto :done
    :original
    invoke-static {p0, p1}, LX/0D9G;->gramForgePerformNotInterested(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    :done
    sget-object v0, LX/00F8;->A00:LX/00F8;
    return-object v0
.end method"""

def patch_current(root: Path, *, check: bool = False) -> list[str]:
    """Instagram 454.0.0.54.77: send organic UFI tap to its real menu action."""
    owner_path = only_path(root, "0Bhj")
    callback_path = only_path(root, "0IAt")
    organic_path = only_path(root, "06VX")
    owner, callback, organic = (p.read_text() for p in (
        owner_path, callback_path, organic_path))
    factory = only_method(owner, "A0G(LX/14ys;Ljava/lang/Integer;JJ)LX/00e5;")
    if ('"clips_ufi_more_button_component"' not in factory
            or "LX/0Bhj;->A0F(" not in factory):
        raise PatchMismatch("new Reels More factory changed")
    renderer = only_method(owner, "A0F(LX/14ys;LX/0Bhj;Ljava/lang/Integer;Ljava/lang/String;Lkotlin/jvm/functions/Function1;JJZZ)LX/00e5;")
    accessibility = """    const v1, 0x7f13594a

    invoke-static {v7, v1}, LX/00P2;->A0Q(LX/0FY3;I)Ljava/lang/String;"""
    drawable = """    :cond_6
    invoke-static {v7, v0}, LX/00P2;->A0P(LX/0FY3;I)Landroid/graphics/drawable/Drawable;"""
    if (renderer.count(accessibility) != 1 or renderer.count(drawable) != 1
            or "const v0, 0x7f0827ed" not in renderer
            or "const v0, 0x7f0827f0" not in renderer
            or "LX/03f3;->A19:Z" not in renderer):
        raise PatchMismatch("Reels More drawable or accessibility contract changed")
    renderer = renderer.replace(accessibility, """    const v1, 0x7f13594a
    iget-boolean v15, v5, LX/03f3;->A19:Z
    if-nez v15, :gramforge_more_accessibility
    const v1, 0x7f131e9b
    :gramforge_more_accessibility
    invoke-static {v7, v1}, LX/00P2;->A0Q(LX/0FY3;I)Ljava/lang/String;""", 1)
    renderer = renderer.replace(drawable, """    :cond_6
    iget-boolean v14, v5, LX/03f3;->A19:Z
    if-nez v14, :gramforge_more_drawable
    const v0, 0x7f0825a0
    :gramforge_more_drawable
    invoke-static {v7, v0}, LX/00P2;->A0P(LX/0FY3;I)Landroid/graphics/drawable/Drawable;""", 1)
    updated_owner = owner.replace(only_method(owner, "A0F(LX/14ys;LX/0Bhj;Ljava/lang/Integer;Ljava/lang/String;Lkotlin/jvm/functions/Function1;JJZZ)LX/00e5;"), renderer, 1)
    handler = only_method(callback, "invoke(Ljava/lang/Object;Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;")
    if (handler.count("    :pswitch_5\n    check-cast v0, LX/03f3;") != 1
            or "ClipsOrganicMediaItemViewMoreOptionsController_showSimplifiedContextMenu" not in handler
            or "LX/06VX;->A0a(Lcom/instagram/feed/media/mediaoption/MediaOption$Option;)V" not in organic
            or "ClipsOrganicMoreOptionsHelper_handleSeeFewer" not in organic
            or "gramForgeSelectOrganicNotInterested" in handler):
        raise PatchMismatch("new organic UFI action is not structurally verified")
    anchor = """    iput-object v8, v3, LX/06UU;->A01:LX/07FC;

    iget-object v1, v3, LX/06UU;->A0P:LX/06UO;"""
    if handler.count(anchor) != 1:
        raise PatchMismatch("organic action entry changed")
    hook = """    iput-object v8, v3, LX/06UU;->A01:LX/07FC;

    # gramForgeSelectOrganicNotInterested: execute Instagram's genuine organic
    # More > Not interested handler; ads have a separate :pswitch_4 callback.
    iget-object v1, v3, LX/06UU;->A0Z:LX/0VE9;
    invoke-interface {v1}, LX/0VE9;->getValue()Ljava/lang/Object;
    move-result-object v1
    check-cast v1, LX/06VT;
    iget-object v1, v1, LX/06VT;->A0F:LX/06VX;
    iget-object v4, v0, LX/03f3;->A0g:Lcom/instagram/feed/media/Media;
    if-nez v4, :gramforge_has_media
    invoke-virtual {v0}, LX/03f3;->A0K()LX/07ks;
    move-result-object v4
    iget-object v4, v4, LX/07ks;->A00:Lcom/instagram/feed/media/Media;
    :gramforge_has_media
    if-eqz v4, :goto_1
    const-string v6, "simplified_overflow_menu"
    invoke-virtual {v1, v0, v8, v4, v6}, LX/06VX;->AWT(LX/03f3;LX/07FC;Lcom/instagram/feed/media/Media;Ljava/lang/String;)V
    sget-object v4, Lcom/instagram/feed/media/mediaoption/MediaOption$Option;->NOT_INTERESTED:Lcom/instagram/feed/media/mediaoption/MediaOption$Option;
    invoke-virtual {v1, v4}, LX/06VX;->A0a(Lcom/instagram/feed/media/mediaoption/MediaOption$Option;)V
    goto/16 :goto_1

    iget-object v1, v3, LX/06UU;->A0P:LX/06UO;"""
    # No smali comments beginning with '#' in the body other than valid
    # comment lines. Keep the old branch as a never-entered fallback.
    updated = callback.replace(handler, handler.replace(anchor, hook, 1), 1)
    if not check:
        owner_path.write_text(updated_owner)
        callback_path.write_text(updated)
    return ["organic UFI invokes native Not interested", "Not interested eye-off icon and accessibility label", "ads unchanged"]


def patch_456(root: Path, *, check: bool = False) -> list[str]:
    """Turn organic Instagram 456 Reels More into one-tap Not interested.

    Reuse the native organic More sheet, then press its real Not interested
    option when the UI appears. This retains Instagram's media-specific
    handler and avoids dispatching an option against a stale reel.
    Sponsored media continue to use the original More button.
    """
    reels_path = only_path(root, "0FAp")
    callback_path = only_path(root, "0JcX")
    reels = reels_path.read_text()
    callback = callback_path.read_text()
    if ".class public final LX/0FAp;" not in reels:
        raise PatchMismatch("456 Reels component changed")
    owner = only_method(
        reels,
        "A0F(LX/0BY7;LX/0FAp;Ljava/lang/Integer;Ljava/lang/String;"
        "Lkotlin/jvm/functions/Function1;JJZZ)LX/01Vj;",
    )
    drawable = """    const v0, 0x7f082848

    if-eqz v2, :cond_6

    const v0, 0x7f082845

    :cond_6"""
    accessibility = """    const v1, 0x7f135acc

    invoke-static {v7, v1}, LX/01LA;->A0N(LX/0mnw;I)Ljava/lang/String;

    move-result-object v1"""
    if (
        owner.count(drawable) != 1
        or owner.count(accessibility) != 1
        or owner.count("iget-object v10, v6, LX/0FAp;->A04:LX/0Nfu;") != 1
        or owner.count("move-result-object v5") != 1
        or ":gramforge_ad_more" in owner
    ):
        raise PatchMismatch("456 Reels More drawable/accessibility contract changed")
    icon = drawable + """
    iget-boolean v8, v5, LX/04Dh;->A19:Z
    if-nez v8, :gramforge_ad_more
    const v0, 0x7f0825f6
    :gramforge_ad_more"""
    accessible = accessibility + """
    iget-boolean v10, v5, LX/04Dh;->A19:Z
    if-nez v10, :gramforge_ad_more_label
    const-string v1, "Not interested"
    :gramforge_ad_more_label"""
    native = only_method(
        callback, "A00(ILjava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;"
    )
    anchor = """    iget-object v0, v2, LX/0FAp;->A04:LX/0Nfu;

    invoke-interface {v0}, LX/0Nfu;->ClC()LX/04Dh;

    move-result-object v2

    invoke-interface {v0}, LX/0Nfu;->ClE()LX/09YX;

    move-result-object v1

    invoke-virtual {p2}, LX/00gM;->A00()Landroid/view/View;

    move-result-object v0

    invoke-virtual {v3, v0, v2, v1}, LX/09CX;->A01(Landroid/view/View;LX/04Dh;LX/09YX;)V"""
    if (
        native.count(anchor) != 1
        or native.count("check-cast v2, LX/0FAp;") != 1
        or ".locals 13" not in native
        or not re.search(r"(?m)^\s*:pswitch_11\s*$", native)
    ):
        raise PatchMismatch("456 organic Reels More action changed")
    hook = anchor + """
    # Only organic Reels automatically select the native Not interested row.
    iget-boolean v4, v2, LX/04Dh;->A19:Z
    if-nez v4, :gramforge_original_more
    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper;->schedule(Landroid/view/View;)V
    :gramforge_original_more"""

    assets = Path(__file__).resolve().parents[1] / "assets/smali/not-interested"
    helper_names = ("NotInterestedTapper.smali", "NotInterestedTapper$1.smali")
    for name in helper_names:
        helper = assets / name
        if not helper.is_file() or f"Lcom/gramforge/{name[:-6]};" not in helper.read_text():
            raise PatchMismatch(f"verified 456 native tap helper missing: {name}")
        if list(root.glob(f"smali*/com/gramforge/{name}")):
            raise PatchMismatch(f"native tap helper already present: {name}")
    target = root / reels_path.relative_to(root).parts[0] / "com/gramforge"
    if not check:
        patched_owner = owner.replace(drawable, icon, 1).replace(
            accessibility, accessible, 1
        )
        reels_path.write_text(reels.replace(owner, patched_owner, 1))
        callback_path.write_text(callback.replace(native, native.replace(anchor, hook, 1), 1))
        target.mkdir(parents=True, exist_ok=True)
        for name in helper_names:
            (target / name).write_bytes((assets / name).read_bytes())
    return ["one-tap organic Not interested", "eye-off icon and label", "sponsored More unchanged"]



def patch_457(root: Path, *, check: bool = False) -> list[str]:
    """Turn organic Instagram 457 Reels More into one-tap Not interested.

    Reuse the native organic More sheet, then press its real Not interested
    option when the UI appears. This retains Instagram's media-specific
    handler and avoids dispatching an option against a stale reel.
    Sponsored media continue to use the original More button.
    """
    reels_path = only_path(root, "01F1")
    callback_path = only_path(root, "0E3I")
    reels = reels_path.read_text()
    callback = callback_path.read_text()
    if ".class public final LX/01F1;" not in reels:
        raise PatchMismatch("457 Reels component changed")
    owner = only_method(
        reels,
        "A0F(LX/0N57;LX/01F1;Ljava/lang/Integer;Ljava/lang/String;"
        "Lkotlin/jvm/functions/Function1;JJZZ)LX/04Pb;",
    )
    drawable = """    const v0, 0x7f08118f

    if-eqz v2, :cond_6

    const v0, 0x7f08118c

    :cond_6"""
    accessibility = """    const v0, 0x7f135ba6

    invoke-static {v9, v0}, LX/01x4;->A0O(LX/0eum;I)Ljava/lang/String;

    move-result-object v0"""
    if (
        owner.count(drawable) != 1
        or owner.count(accessibility) != 1
        or owner.count("iget-object v12, v8, LX/01F1;->A04:LX/0MrB;") != 1
        or owner.count("move-result-object v5") != 1
        or ":gramforge_ad_more" in owner
    ):
        raise PatchMismatch("457 Reels More drawable/accessibility contract changed")
    icon = drawable + """
    iget-boolean v4, v7, LX/075A;->A19:Z
    if-nez v4, :gramforge_ad_more
    const v0, 0x7f080f7a
    :gramforge_ad_more"""
    accessible = accessibility + """
    iget-boolean v4, v7, LX/075A;->A19:Z
    if-nez v4, :gramforge_ad_more_label
    const-string v0, "Not interested"
    :gramforge_ad_more_label"""
    native = only_method(
        callback, "A05(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;"
    )
    anchor = """    iget-object v0, v2, LX/01F1;->A04:LX/0MrB;

    invoke-interface {v0}, LX/0MrB;->CXq()LX/075A;

    move-result-object v2

    invoke-interface {v0}, LX/0MrB;->CXs()LX/0Ddj;

    move-result-object v1

    invoke-virtual {p1}, LX/00oB;->A00()Landroid/view/View;

    move-result-object v0

    invoke-virtual {p0, v0, v2, v1}, LX/0Cfu;->A01(Landroid/view/View;LX/075A;LX/0Ddj;)V"""
    if (
        native.count(anchor) != 1
        or native.count("check-cast v2, LX/01F1;") != 1
        or ".locals 3" not in native
        or "const v0, 0x3c00c" not in native
    ):
        raise PatchMismatch("457 organic Reels More action changed")
    hook = anchor + """
    # Only organic Reels automatically select the native Not interested row.
    iget-boolean v1, v2, LX/075A;->A19:Z
    if-nez v1, :gramforge_original_more
    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper;->schedule(Landroid/view/View;)V
    :gramforge_original_more"""

    assets = Path(__file__).resolve().parents[1] / "assets/smali/not-interested"
    helper_names = ("NotInterestedTapper.smali", "NotInterestedTapper$1.smali")
    for name in helper_names:
        helper = assets / name
        if not helper.is_file() or f"Lcom/gramforge/{name[:-6]};" not in helper.read_text():
            raise PatchMismatch(f"verified 457 native tap helper missing: {name}")
        if list(root.glob(f"smali*/com/gramforge/{name}")):
            raise PatchMismatch(f"native tap helper already present: {name}")
    target = root / reels_path.relative_to(root).parts[0] / "com/gramforge"
    if not check:
        patched_owner = owner.replace(drawable, icon, 1).replace(
            accessibility, accessible, 1
        )
        reels_path.write_text(reels.replace(owner, patched_owner, 1))
        callback_path.write_text(callback.replace(native, native.replace(anchor, hook, 1), 1))
        target.mkdir(parents=True, exist_ok=True)
        for name in helper_names:
            (target / name).write_bytes((assets / name).read_bytes())
    return ["one-tap organic Not interested", "eye-off icon and label", "sponsored More unchanged"]


def patch_458(root: Path, *, check: bool = False) -> list[str]:
    """Turn organic Instagram 458 Reels More into one-tap Not interested."""
    reels_path = only_path(root, "0JxE")
    callback_path = only_path(root, "0C85")
    reels = reels_path.read_text()
    callback = callback_path.read_text()
    if ".class public final LX/0JxE;" not in reels:
        raise PatchMismatch("458 Reels component changed")
    owner = only_method(
        reels,
        "A0F(LX/0lnn;LX/0JxE;Ljava/lang/Integer;Ljava/lang/String;"
        "Lkotlin/jvm/functions/Function1;JJZZ)LX/04Kb;",
    )
    drawable = """    const v0, 0x7f08128c

    if-eqz v2, :cond_6

    const v0, 0x7f081289

    :cond_6"""
    accessibility = """    const v1, 0x7f135ddd

    invoke-static {v7, v1}, LX/03Zl;->A0P(LX/0lks;I)Ljava/lang/String;

    move-result-object v1"""
    if (
        owner.count(drawable) != 1
        or owner.count(accessibility) != 1
        or owner.count("iget-object v10, v6, LX/0JxE;->A04:LX/0TA7;") != 1
        or owner.count("move-result-object v5") != 1
        or ":gramforge_ad_more" in owner
    ):
        raise PatchMismatch("458 Reels More drawable/accessibility contract changed")
    # Keep v0 (drawable id) / v1 (label) intact for ads; use v4 for the sponsored flag.
    icon = drawable + """
    iget-boolean v4, v5, LX/0050;->A13:Z
    if-nez v4, :gramforge_ad_more
    const v0, 0x7f08107a
    :gramforge_ad_more"""
    accessible = accessibility + """
    iget-boolean v4, v5, LX/0050;->A13:Z
    if-nez v4, :gramforge_ad_more_label
    const-string v1, "Not interested"
    :gramforge_ad_more_label"""
    # The More button's click listener is the component's A07: 0C85 case 2.
    listener = """    const/4 v1, 0x2

    new-instance v0, LX/0C85;

    invoke-direct {v0, p0, v1}, LX/0C85;-><init>(Ljava/lang/Object;I)V

    iput-object v0, p0, LX/0JxE;->A07:Lkotlin/jvm/functions/Function1;"""
    if reels.count(listener) != 1:
        raise PatchMismatch("458 Reels More click listener changed")
    native = only_method(callback, "invoke(Ljava/lang/Object;)Ljava/lang/Object;")
    anchor = """    iget-object v0, v2, LX/0JxE;->A04:LX/0TA7;

    invoke-interface {v0}, LX/0TA7;->CP6()LX/0050;

    move-result-object v2

    invoke-interface {v0}, LX/0TA7;->CP8()LX/0AUw;

    move-result-object v1
"""
    if (
        native.count(anchor + "\n    goto/16 :goto_5") != 1
        or native.count("check-cast v9, LX/00dB;") < 1
        or "->A02(Landroid/view/View;LX/0050;LX/0AUw;)V" not in native
        or ".locals 17" not in native
    ):
        raise PatchMismatch("458 organic Reels More action changed")
    # v9 is the click event, v2 the media; v0 is free until goto_5 reassigns it.
    hook = anchor + """
    # Only organic Reels automatically select the native Not interested row.
    iget-boolean v0, v2, LX/0050;->A13:Z
    if-nez v0, :gramforge_original_more
    invoke-virtual {v9}, LX/00dB;->A00()Landroid/view/View;
    move-result-object v0
    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper;->schedule(Landroid/view/View;)V
    :gramforge_original_more
"""

    assets = Path(__file__).resolve().parents[1] / "assets/smali/not-interested"
    helper_names = ("NotInterestedTapper.smali", "NotInterestedTapper$1.smali")
    for name in helper_names:
        helper = assets / name
        if not helper.is_file() or f"Lcom/gramforge/{name[:-6]};" not in helper.read_text():
            raise PatchMismatch(f"verified 458 native tap helper missing: {name}")
        if list(root.glob(f"smali*/com/gramforge/{name}")):
            raise PatchMismatch(f"native tap helper already present: {name}")
    target = root / reels_path.relative_to(root).parts[0] / "com/gramforge"
    if not check:
        patched_owner = owner.replace(drawable, icon, 1).replace(
            accessibility, accessible, 1
        )
        reels_path.write_text(reels.replace(owner, patched_owner, 1))
        callback_path.write_text(callback.replace(native, native.replace(anchor, hook, 1), 1))
        target.mkdir(parents=True, exist_ok=True)
        for name in helper_names:
            (target / name).write_bytes((assets / name).read_bytes())
    return ["one-tap organic Not interested", "eye-off icon and label", "sponsored More unchanged"]


def patch_459(root: Path, *, check: bool = False) -> list[str]:
    """Turn organic Instagram 459 Reels More into one-tap Not interested."""
    reels_path = only_path(root, "0LBs")
    callback_path = only_path(root, "0SG9")
    reels = reels_path.read_text()
    callback = callback_path.read_text()
    if ".class public final LX/0LBs;" not in reels:
        raise PatchMismatch("459 Reels component changed")
    owner = only_method(
        reels,
        "A0F(LX/0OEP;LX/0LBs;Ljava/lang/Integer;Ljava/lang/String;"
        "Lkotlin/jvm/functions/Function1;JJZZ)LX/07xZ;",
    )
    drawable = """    const v0, 0x7f08128e

    if-eqz v2, :cond_6

    const v0, 0x7f08128b

    :cond_6"""
    accessibility = """    const v0, 0x7f135eee

    invoke-static {v9, v0}, LX/07mh;->A0Q(LX/0mty;I)Ljava/lang/String;

    move-result-object v0"""
    if (
        owner.count(drawable) != 1
        or owner.count(accessibility) != 1
        or owner.count("iget-object v12, v8, LX/0LBs;->A04:LX/0Zwm;") != 1
        or owner.count("move-result-object v7") != 1
        or owner.count("iget-boolean v0, v7, LX/05t1;->A14:Z") != 1
        or "v4" in owner.split(drawable)[1].split("const-wide/16 v3, 0x0")[0]
        or ":gramforge_ad_more" in owner
    ):
        raise PatchMismatch("459 Reels More drawable/accessibility contract changed")
    # Keep v0 (drawable id / label) intact for ads; v7 is the media and v4 is free
    # until A0F writes it as a wide pair near the end.
    icon = drawable + """
    iget-boolean v4, v7, LX/05t1;->A14:Z
    if-nez v4, :gramforge_ad_more
    const v0, 0x7f08107c
    :gramforge_ad_more"""
    accessible = accessibility + """
    iget-boolean v4, v7, LX/05t1;->A14:Z
    if-nez v4, :gramforge_ad_more_label
    const-string v0, "Not interested"
    :gramforge_ad_more_label"""
    # The More button's click listener is the component's A07: 0SG9 case 0x2a.
    listener = """    const/16 v1, 0x2a

    new-instance v0, LX/0SG9;

    invoke-direct {v0, p0, v1}, LX/0SG9;-><init>(Ljava/lang/Object;I)V

    iput-object v0, p0, LX/0LBs;->A07:Lkotlin/jvm/functions/Function1;"""
    if reels.count(listener) != 1:
        raise PatchMismatch("459 Reels More click listener changed")
    native = only_method(callback, "invoke(Ljava/lang/Object;)Ljava/lang/Object;")
    anchor = """    iget-object v0, v2, LX/0LBs;->A04:LX/0Zwm;

    invoke-interface {v0}, LX/0Zwm;->CLr()LX/05t1;

    move-result-object v2

    invoke-interface {v0}, LX/0Zwm;->CLt()LX/0Cis;

    move-result-object v1
"""
    tail = """
    invoke-virtual {v14}, LX/00YT;->A00()Landroid/view/View;

    move-result-object v0

    invoke-virtual {v3, v0, v2, v1}, LX/0Bgu;->A02(Landroid/view/View;LX/05t1;LX/0Cis;)V
"""
    if (
        native.count(anchor + tail) != 1
        or native.count("    :pswitch_2c\n    check-cast v14, LX/00YT;") != 1
        or ".locals 21" not in native
        or "move-object/from16 v14, p1" not in native
    ):
        raise PatchMismatch("459 organic Reels More action changed")
    # v14 is the click event, v2 the media; v0 is free until A00() reassigns it.
    hook = anchor + """
    # Only organic Reels automatically select the native Not interested row.
    iget-boolean v0, v2, LX/05t1;->A14:Z
    if-nez v0, :gramforge_original_more
    invoke-virtual {v14}, LX/00YT;->A00()Landroid/view/View;
    move-result-object v0
    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper;->schedule(Landroid/view/View;)V
    :gramforge_original_more
"""

    assets = Path(__file__).resolve().parents[1] / "assets/smali/not-interested"
    helper_names = ("NotInterestedTapper.smali", "NotInterestedTapper$1.smali")
    for name in helper_names:
        helper = assets / name
        if not helper.is_file() or f"Lcom/gramforge/{name[:-6]};" not in helper.read_text():
            raise PatchMismatch(f"verified 459 native tap helper missing: {name}")
        if list(root.glob(f"smali*/com/gramforge/{name}")):
            raise PatchMismatch(f"native tap helper already present: {name}")
    target = root / reels_path.relative_to(root).parts[0] / "com/gramforge"
    if not check:
        patched_owner = owner.replace(drawable, icon, 1).replace(
            accessibility, accessible, 1
        )
        reels_path.write_text(reels.replace(owner, patched_owner, 1))
        callback_path.write_text(callback.replace(native, native.replace(anchor, hook, 1), 1))
        target.mkdir(parents=True, exist_ok=True)
        for name in helper_names:
            (target / name).write_bytes((assets / name).read_bytes())
    return ["one-tap organic Not interested", "eye-off icon and label", "sponsored More unchanged"]


def patch(root: Path, *, check: bool = False) -> list[str]:
    candidates = list(root.glob("smali*/X/0LBs.smali"))
    if len(candidates) == 1 and '"clips_ufi_more_button_component"' in candidates[0].read_text():
        return patch_459(root, check=check)
    candidates = list(root.glob("smali*/X/0JxE.smali"))
    if len(candidates) == 1 and '"clips_ufi_more_button_component"' in candidates[0].read_text():
        return patch_458(root, check=check)
    candidates = list(root.glob("smali*/X/01F1.smali"))
    if len(candidates) == 1 and '"clips_ufi_more_button_component"' in candidates[0].read_text():
        return patch_457(root, check=check)
    if list(root.glob("smali*/X/0FAp.smali")):
        return patch_456(root, check=check)
    if list(root.glob("smali*/X/0Bhj.smali")):
        return patch_current(root, check=check)
    reels_path = only_path(root, "09LB")
    action_path = only_path(root, "0D9G")
    reels = reels_path.read_text()
    action = action_path.read_text()

    old = only_method(reels, REELS_METHOD)
    if '"clips_ufi_more_button_component"' not in old or '->A0E(' not in old:
        raise PatchMismatch("Reels More factory no longer matches expected renderer")
    if reels.count(f"{REELS_OWNER}->{REELS_METHOD}") < 1:
        raise PatchMismatch("Reels More factory has no call sites")
    if "gramForgeNotInterested" in reels or "gramForgePerformNotInterested" in action:
        raise PatchMismatch("patch has already been applied")
    native = only_method(action, "A04(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;")
    if NATIVE_ACTION_MARKER not in native or "LX/03RU;->A00:LX/01wu;" not in native:
        raise PatchMismatch("native Not interested action has changed")
    native_button_path = only_path(root, "0SgP")
    native_button = native_button_path.read_text()
    if 'ClipsNotInterestedButtonComponent_render' not in native_button or 'gramForgeOwner' in native_button:
        raise PatchMismatch("native Not interested component is missing")
    original_more = only_path(root, "04RW").read_text()
    if not all(marker in original_more for marker in (
        "ClipsOrganicMoreOptionsHelper_handleSeeFewer",
        ".method public final AWI(LX/04Pd;LX/05C5;Lcom/instagram/feed/media/Media;Ljava/lang/String;)V",
        ".method public final A0b(Lcom/instagram/feed/media/mediaoption/MediaOption$Option;)V",
    )):
        raise PatchMismatch("organic More > Not interested action has changed")
    component = only_method(reels, "A0o(LX/00CS;)LX/05x0;")
    duplicate = re.compile(r"(:goto_f\s+)invoke-virtual \{v5, v0\}, LX/00B5;->A00\(LX/05x0;\)V")
    if len(duplicate.findall(component)) != 1:
        raise PatchMismatch("cannot suppress the native duplicate Not interested row")

    # Keep the original More renderer for ads, replacing only its organic path.
    idx = old.find("    iget-boolean v0, p0, LX/09LB;->A08:Z")
    if idx < 0:
        raise PatchMismatch("More factory eligibility branch changed")
    entry = old[:idx]
    if "    :cond_1\n" not in entry:
        raise PatchMismatch("More factory entry label changed")
    hook = ("    iget-object v0, p0, LX/09LB;->A03:LX/0Nwj;\n"
            "    invoke-interface {v0}, LX/0Nwj;->CgY()LX/04Pd;\n"
            "    move-result-object v0\n"
            "    iget-boolean v0, v0, LX/04Pd;->A19:Z\n"
            "    if-nez v0, :gramforge_original_more\n"
            "    move-object/from16 v0, p0\n"
            "    move-wide/from16 v1, p3\n"
            "    move-wide/from16 v3, p5\n"
            "    invoke-direct/range {v0 .. v4}, LX/09LB;->gramForgeNotInterested(JJ)LX/05x0;\n"
            "    move-result-object v1\n"
            "    return-object v1\n"
            "    :gramforge_original_more\n\n")
    updated_factory = old[:idx] + hook + old[idx:]
    updated_factory = updated_factory.replace(REELS_METHOD, REELS_NEW_METHOD, 1)
    updated_component = duplicate.sub(r"\1const/4 v0, 0x0\n    invoke-virtual {v5, v0}, LX/00B5;->A00(LX/05x0;)V", component, count=1)
    updated_reels = reels.replace(old, updated_factory, 1).replace(component, updated_component, 1)
    updated_reels = updated_reels.replace(f"{REELS_OWNER}->{REELS_METHOD}", f"{REELS_OWNER}->{REELS_NEW_METHOD}")
    updated_reels += "\n" + ORGANIC_FACTORY + "\n" + ORIGINAL_MORE_ACTION + "\n"
    original_perform = native.replace(" A04(", " gramForgePerformNotInterested(", 1)
    updated_action = action.replace(native, DIRECT_WRAPPER + "\n\n" + original_perform + "\n\n" + DISPATCH_MORE_ACTION, 1)
    updated_native_button = native_button.replace(
        ".super LX/009q;", ".super LX/009q;\n\n.field public gramForgeOwner:LX/09LB;", 1
    )
    if updated_native_button == native_button:
        raise PatchMismatch("native Not interested component superclass changed")
    if not check:
        reels_path.write_text(updated_reels)
        action_path.write_text(updated_action)
        native_button_path.write_text(updated_native_button)
    return ["organic Reels action", "immediate More-menu Not interested callback"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    try:
        labels = patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Reels Not interested patch incompatible: {exc}\n")
    print("GramForge Reels Not interested " + ("verified" if args.check else "patched") + ": " + ", ".join(labels))
