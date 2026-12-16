"""Small synthetic 459 contracts; no stock APK or proprietary method bodies."""
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PATCHES = {name: runpy.run_path(str(ROOT / "tools" / ("patch-" + name + ".py")))
           for name in ("reels-actions", "reels-not-interested", "comment-filter",
                        "message-requests-link", "notification-prompts")}


def put(root, name, text):
    path = root / "smali_classes29" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*.smali")}


def reels_actions(root):
    entries = [
        ("A0K", "(LX/0OEP;LX/0Wbm;JJZ)LX/0LDf;", "new-instance v1, LX/0LDf;"),
        ("A0B", "(LX/0OEP;JJ)LX/00bB;", "const v17, 0x7f0b362d"),
        ("A0L", "(LX/0OEP;JJ)LX/0LDn;", "new-instance v1, LX/0LDn;"),
        ("A0C", "(LX/0OEP;JJ)LX/00bB;", 'const-string v11, "save_count"\n    const v17, 0x7f0b3907'),
    ]
    methods = [f".method private final {n}{d}\n    .locals 25\n    {marker}\n    return-object v1\n.end method"
               for n, d, marker in entries]
    calls = [f"    invoke-direct {{v7}}, LX/0LBs;->{n}{d}\n    move-result-object v0\n"
             "    invoke-virtual {v6, v0}, LX/00bG;->A00(LX/08Fb;)V" for n, d, _ in entries]
    owner = put(root, "X/0LBs.smali", ".class public final LX/0LBs;\n" + "\n".join(methods)
                + '\n.method public final A0o(LX/06kW;)LX/08Fb;\n    .locals 12\n'
                '    const-string v1, "clips_ufi_more_button_component"\n' + "\n".join(calls)
                + "\n    return-object v6\n.end method\n")
    builder = put(root, "X/00bG.smali", """.class public final LX/00bG;
.method public final A00(LX/08Fb;)V
    .locals 1
    if-eqz p1, :done
    invoke-interface {v0, p1}, Ljava/util/List;->add(Ljava/lang/Object;)Z
    :done
    return-void
.end method
""")
    return owner, builder


def reels_not_interested(root):
    owner = put(root, "X/0LBs.smali", """.class public final LX/0LBs;
.method public static final A0F(LX/0OEP;LX/0LBs;Ljava/lang/Integer;Ljava/lang/String;Lkotlin/jvm/functions/Function1;JJZZ)LX/07xZ;
    .locals 21
    const-string v1, "clips_ufi_more_button_component"
    iget-object v12, v8, LX/0LBs;->A04:LX/0Zwm;
    move-result-object v7
    const v0, 0x7f135eee

    invoke-static {v9, v0}, LX/07mh;->A0Q(LX/0mty;I)Ljava/lang/String;

    move-result-object v0
    iget-boolean v0, v7, LX/05t1;->A14:Z
    const v0, 0x7f08128e

    if-eqz v2, :cond_6

    const v0, 0x7f08128b

    :cond_6
    const-wide/16 v3, 0x0
    return-object v0
.end method
.method public constructor <init>()V
    .locals 3
    const/16 v1, 0x2a

    new-instance v0, LX/0SG9;

    invoke-direct {v0, p0, v1}, LX/0SG9;-><init>(Ljava/lang/Object;I)V

    iput-object v0, p0, LX/0LBs;->A07:Lkotlin/jvm/functions/Function1;
.end method
""")
    callback = put(root, "X/0SG9.smali", """.class public final LX/0SG9;
.method public final bridge synthetic invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 21
    move-object/from16 v14, p1
    :pswitch_2c
    check-cast v14, LX/00YT;
    iget-object v0, v2, LX/0LBs;->A04:LX/0Zwm;

    invoke-interface {v0}, LX/0Zwm;->CLr()LX/05t1;

    move-result-object v2

    invoke-interface {v0}, LX/0Zwm;->CLt()LX/0Cis;

    move-result-object v1

    invoke-virtual {v14}, LX/00YT;->A00()Landroid/view/View;

    move-result-object v0

    invoke-virtual {v3, v0, v2, v1}, LX/0Bgu;->A02(Landroid/view/View;LX/05t1;LX/0Cis;)V
    return-object v0
.end method
""")
    return owner, callback


def comment_filter(root):
    p = PATCHES["comment-filter"]
    row = put(root, "X/0Cqi.smali", ".class public abstract LX/0Cqi;\n"
              + p["COMMENT_ROW_459_SIGNATURE"] + "\n    .locals 94\n"
              + p["COMMENT_ROW_459_ANCHOR"] + "\n"
              "    iget-object v0, v2, LX/0Dnr;->A0V:Ljava/lang/String;\n"
              "    iget-object v0, v2, LX/0Dnr;->A0Q:Ljava/lang/String;\n"
              "    sget-object v38, LX/0008;->A0C:Ljava/lang/Integer;\n"
              "    return-void\n.end method\n")
    model = put(root, "com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali",
                ".class public final Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;\n"
                + p["MODEL_459_SIGNATURE"] + "\n    .locals 71\n" + p["MODEL_459_ANCHOR"]
                + "\n    return-object v2\n.end method\n")
    display1 = put(root, "X/0ELO.smali",
                   "    iget-object v0, v5, LX/0DN0;->A0C:Ljava/util/List;\n\n"
                   "    move-object/from16 v79, v0")
    display2 = put(root, "X/0De4.smali",
                   "    iget-object v0, v10, LX/0DN0;->A0C:Ljava/util/List;\n\n"
                   "    invoke-static {v0}, LX/03zR;->A03(Ljava/lang/Iterable;)LX/03zW;")
    return row, model, display1, display2


def message_requests(root):
    view = "iget-object v2, v0, LX/06Sq;->A0X:Lcom/instagram/common/ui/widget/touchinterceptorlayout/TouchInterceptorFrameLayout;"
    controller = put(root, "X/06Sq.smali", f""".class public final LX/06Sq;
.field public static final __redex_internal_original_name:Ljava/lang/String; = "DirectInboxFragment"
.method public final onCreateView(Landroid/view/LayoutInflater;Landroid/view/ViewGroup;Landroid/os/Bundle;)Landroid/view/View;
    .locals 3
    {view}
    if-eqz v1, :other
    return-object v2
    :other
    {view}
    return-object v2
    :third
    return-object v2
.end method
""")
    compose = put(root, "X/0e1d.smali", """.class public final LX/0e1d;
.method public static final A01(LX/1Olg;LX/07EE;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;I)V
    .locals 17
    iget-object v2, v6, LX/07EE;->A02:Ljava/lang/Boolean;
    const-string v0, "header_action_button"
    invoke-static/range {v11 .. v16}, LX/08dU;->A1e(LX/1Olg;LX/070k;LX/08cm;Ljava/lang/String;J)V
    return-void
.end method
.method public static final A03(LX/1Olg;LX/07EE;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;I)V
    .locals 16
    const-string v4, "header_action_button"
    invoke-static/range {v8 .. v14}, LX/08dU;->A0i(LX/1Olg;LX/070k;LX/08cm;LX/08cQ;Ljava/lang/String;J)V
    return-void
.end method
""")
    return controller, compose


@pytest.mark.parametrize("name,fixture,checks", [
    ("reels-actions", reels_actions, [(0, "const/4 v0, 0x0", 4)]),
    ("reels-not-interested", reels_not_interested, [(0, '"Not interested"', 1), (0, "const v0, 0x7f08107c", 1), (1, "NotInterestedTapper;->schedule", 1), (1, "if-nez v0, :gramforge_original_more", 1)]),
    ("comment-filter", comment_filter, [(0, "CommentListFilter;->shouldHideRow", 1), (1, "CommentListFilter;->filter", 1), (2, "CommentListFilter;->filter", 1), (3, "CommentListFilter;->filter", 1)]),
    ("message-requests-link", message_requests, [(0, "DirectRequestsHeaderFilter;->install", 3), (1, "Requests header action hidden", 2)]),
])
def test_459_patch_contract(tmp_path, name, fixture, checks):
    paths = fixture(tmp_path)
    patch = PATCHES[name]["patch"]
    before = snapshot(tmp_path)
    patch(tmp_path, check=True)
    assert snapshot(tmp_path) == before
    patch(tmp_path)
    for i, marker, count in checks:
        assert paths[i].read_text().count(marker) == count
    if name == "comment-filter":
        helper = next(tmp_path.glob("smali*/com/gramforge/CommentListFilter.smali")).read_text()
        assert "LX/0Dnr;->A0Q:Ljava/lang/String;" in helper
        assert "LX/0Dnr;->A0V:Ljava/lang/String;" in helper
        assert "LX/0Dnr;->A0M:Ljava/lang/Integer;" in helper
        assert "LX/0008;->A0C:Ljava/lang/Integer;" in helper
    if name == "reels-not-interested":
        owner = paths[0].read_text()
        assert owner.count("iget-boolean v4, v7, LX/05t1;->A14:Z") == 2
        assert paths[1].read_text().count("LX/0Bgu;->A02(") == 1


@pytest.mark.parametrize("name,fixture,index,old,new", [
    ("reels-actions", reels_actions, 0, "0x7f0b362d", "0x7f0b1234"),
    ("reels-actions", reels_actions, 1, "if-eqz p1", "if-nez p1"),
    ("reels-not-interested", reels_not_interested, 0, "0x7f08128e", "0x7f080001"),
    ("reels-not-interested", reels_not_interested, 0, "const/16 v1, 0x2a", "const/16 v1, 0x2b"),
    ("reels-not-interested", reels_not_interested, 0, "const-wide/16 v3, 0x0", "const/4 v4, 0x0"),
    ("reels-not-interested", reels_not_interested, 1, "->CLt()", "->CLu()"),
    ("reels-not-interested", reels_not_interested, 1, "check-cast v14, LX/00YT;", "check-cast v14, LX/00YU;"),
    ("comment-filter", comment_filter, 0, "0x29ce3e93", "0x11111111"),
    ("comment-filter", comment_filter, 0, "->A0V:", "->A0W:"),
    ("comment-filter", comment_filter, 3, "->A03(", "->A04("),
    ("message-requests-link", message_requests, 0, "->A0X:", "->A0Y:"),
    ("message-requests-link", message_requests, 1, "->A1e(", "->A1f("),
])
def test_459_patch_rejects_drift_without_mutation(tmp_path, name, fixture, index, old, new):
    path = fixture(tmp_path)[index]
    source = path.read_text()
    assert old in source
    path.write_text(source.replace(old, new))
    before = snapshot(tmp_path)
    with pytest.raises(PATCHES[name]["PatchMismatch"]):
        PATCHES[name]["patch"](tmp_path)
    assert snapshot(tmp_path) == before


def test_notification_prompt_patch_459(tmp_path):
    decoy = put(tmp_path, "X/03FF.smali", ".class public final LX/03FF;\n")
    path = put(tmp_path, "X/07Uu.smali", """.class public final LX/07Uu;
.method public static final A01(Landroid/content/Context;Lcom/instagram/common/session/UserSession;Ljava/lang/String;)Z
    .locals 7
    const-string v5, "preference_has_allowed_push_system_dialog"
    const/4 v0, 0x1
    return v0
.end method
""")
    before = snapshot(tmp_path)
    patch = PATCHES["notification-prompts"]["patch"]
    patch(tmp_path, check=True)
    assert snapshot(tmp_path) == before
    patch(tmp_path)
    assert "const/4 v0, 0x0" in path.read_text()
    assert decoy.read_text() == ".class public final LX/03FF;\n"
