"""Small synthetic 458 contracts; no stock APK or proprietary method bodies."""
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
        ("A0K", "(LX/0lnn;LX/0Qcz;JJZ)LX/0Jz0;", "new-instance v1, LX/0Jz0;"),
        ("A0B", "(LX/0lnn;JJ)LX/06hI;", "const v17, 0x7f0b3637"),
        ("A0L", "(LX/0lnn;JJ)LX/0Jz3;", "new-instance v1, LX/0Jz3;"),
        ("A0C", "(LX/0lnn;JJ)LX/06hI;", 'const-string/jumbo v11, "save_count"\n    const v17, 0x7f0b3917'),
    ]
    methods = [f".method private final {n}{d}\n    .locals 25\n    {marker}\n    return-object v1\n.end method"
               for n, d, marker in entries]
    calls = [f"    invoke-direct {{v7}}, LX/0JxE;->{n}{d}\n    move-result-object v0\n"
             "    invoke-virtual {v6, v0}, LX/06hQ;->A00(LX/07x4;)V" for n, d, _ in entries]
    owner = put(root, "X/0JxE.smali", ".class public final LX/0JxE;\n" + "\n".join(methods)
                + '\n.method public final A0o(LX/02l3;)LX/07x4;\n    .locals 12\n'
                '    const-string v1, "clips_ufi_more_button_component"\n' + "\n".join(calls)
                + "\n    return-object v6\n.end method\n")
    builder = put(root, "X/06hQ.smali", """.class public final LX/06hQ;
.method public final A00(LX/07x4;)V
    .locals 1
    if-eqz p1, :done
    invoke-interface {v0, p1}, Ljava/util/List;->add(Ljava/lang/Object;)Z
    :done
    return-void
.end method
""")
    return owner, builder


def reels_not_interested(root):
    owner = put(root, "X/0JxE.smali", """.class public final LX/0JxE;
.method public static final A0F(LX/0lnn;LX/0JxE;Ljava/lang/Integer;Ljava/lang/String;Lkotlin/jvm/functions/Function1;JJZZ)LX/04Kb;
    .locals 21
    const-string v1, "clips_ufi_more_button_component"
    iget-object v10, v6, LX/0JxE;->A04:LX/0TA7;
    move-result-object v5
    const v0, 0x7f08128c

    if-eqz v2, :cond_6

    const v0, 0x7f081289

    :cond_6
    const v1, 0x7f135ddd

    invoke-static {v7, v1}, LX/03Zl;->A0P(LX/0lks;I)Ljava/lang/String;

    move-result-object v1
    return-object v0
.end method
""")
    owner.write_text(owner.read_text() + """.method public constructor <init>()V
    .locals 3
    const/4 v1, 0x2

    new-instance v0, LX/0C85;

    invoke-direct {v0, p0, v1}, LX/0C85;-><init>(Ljava/lang/Object;I)V

    iput-object v0, p0, LX/0JxE;->A07:Lkotlin/jvm/functions/Function1;
.end method
""")
    callback = put(root, "X/0C85.smali", """.class public final LX/0C85;
.method public final bridge synthetic invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 17
    check-cast v9, LX/00dB;
    iget-object v0, v2, LX/0JxE;->A04:LX/0TA7;

    invoke-interface {v0}, LX/0TA7;->CP6()LX/0050;

    move-result-object v2

    invoke-interface {v0}, LX/0TA7;->CP8()LX/0AUw;

    move-result-object v1

    goto/16 :goto_5
    :goto_5
    invoke-virtual {v3, v0, v2, v1}, LX/0A7U;->A02(Landroid/view/View;LX/0050;LX/0AUw;)V
    return-object v0
.end method
""")
    return owner, callback


def comment_filter(root):
    p = PATCHES["comment-filter"]
    row = put(root, "X/0DZ1.smali", """.class public abstract LX/0DZ1;
.method public static final A00(LX/1Pmk;LX/0IbF;LX/0Drx;LX/0D1m;LX/0lns;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;IIIZZZZZ)V
    .locals 93
    const v1, 0x29ce3e93

    move-object/from16 v0, p0

    invoke-interface {v0, v1}, LX/1Pmk;->HqO(I)V

    const/4 v14, 0x1
    iget-object v8, v3, LX/0Drx;->A0P:Ljava/lang/String;
    return-void
.end method
""")
    model = put(root, "com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali",
                ".class public final Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;\n"
                + p["MODEL_458_SIGNATURE"] + "\n    .locals 71\n" + p["MODEL_458_ANCHOR"]
                + "\n    return-object v2\n.end method\n")
    display1 = put(root, "X/0Dwz.smali",
                   "    iget-object v1, v1, LX/0DMP;->A0C:Ljava/util/List;\n\n"
                   "    move-object/from16 v84, v1")
    display2 = put(root, "X/0Di9.smali",
                   "    iget-object v1, v0, LX/0DMP;->A0C:Ljava/util/List;\n\n"
                   "    invoke-static {v1}, LX/01fI;->A03(Ljava/lang/Iterable;)LX/01fK;")
    return row, model, display1, display2


def message_requests(root):
    controller = put(root, "X/01Le.smali", """.class public final LX/01Le;
.field public static final __redex_internal_original_name:Ljava/lang/String; = "DirectInboxFragment"
.method public final onCreateView(Landroid/view/LayoutInflater;Landroid/view/ViewGroup;Landroid/os/Bundle;)Landroid/view/View;
    .locals 3
    iget-object v2, v0, LX/01Le;->A0W:Lcom/instagram/common/ui/widget/touchinterceptorlayout/TouchInterceptorFrameLayout;
    return-object v2
.end method
""")
    compose = put(root, "X/0fSg.smali", """.class public final LX/0fSg;
.method public static final A01(LX/1Pmk;LX/02XI;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;I)V
    .locals 16
    iget-object v2, v6, LX/02XI;->A02:Ljava/lang/Boolean;
    const-string v0, "header_action_button"
    invoke-static/range {v9 .. v14}, LX/02kG;->A1h(LX/1Pmk;LX/0IbF;LX/06tE;Ljava/lang/String;J)V
    return-void
.end method
.method public static final A03(LX/1Pmk;LX/02XI;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;I)V
    .locals 16
    const-string v5, "header_action_button"
    invoke-static/range {v8 .. v14}, LX/02kG;->A0k(LX/1Pmk;LX/0IbF;LX/06tE;LX/06tF;Ljava/lang/String;J)V
    return-void
.end method
""")
    return controller, compose


@pytest.mark.parametrize("name,fixture,checks", [
    ("reels-actions", reels_actions, [(0, "const/4 v0, 0x0", 4)]),
    ("reels-not-interested", reels_not_interested, [(0, '"Not interested"', 1), (1, "NotInterestedTapper;->schedule", 1), (1, "if-nez v0, :gramforge_original_more", 1)]),
    ("comment-filter", comment_filter, [(0, "CommentListFilter;->shouldHideRow", 1), (1, "CommentListFilter;->filter", 1), (2, "CommentListFilter;->filter", 1), (3, "CommentListFilter;->filter", 1)]),
    ("message-requests-link", message_requests, [(0, "DirectRequestsHeaderFilter;->install", 1), (1, "Requests header action hidden", 2)]),
])
def test_458_patch_contract(tmp_path, name, fixture, checks):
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
        assert "LX/0Drx;->A0P:Ljava/lang/String;" in helper
        assert "LX/0Drx;->A0U:Ljava/lang/String;" in helper
        assert "LX/0DBb;->A05:LX/0DBb;" in helper
    if name == "reels-not-interested":
        assert "if-nez v4, :gramforge_ad_more" in paths[0].read_text()
        assert paths[1].read_text().count("LX/0A7U;->A02(") == 1


@pytest.mark.parametrize("name,fixture,index,old,new", [
    ("reels-actions", reels_actions, 0, "0x7f0b3637", "0x7f0b1234"),
    ("reels-actions", reels_actions, 1, "if-eqz p1", "if-nez p1"),
    ("reels-not-interested", reels_not_interested, 0, "0x7f08128c", "0x7f080001"),
    ("reels-not-interested", reels_not_interested, 1, "->CP8()", "->CP9()"),
    ("reels-not-interested", reels_not_interested, 0, "const/4 v1, 0x2", "const/4 v1, 0x3"),
    ("comment-filter", comment_filter, 0, "0x29ce3e93", "0x11111111"),
    ("comment-filter", comment_filter, 3, "->A0C:", "->A0E:"),
    ("message-requests-link", message_requests, 0, "->A0W:", "->A0X:"),
    ("message-requests-link", message_requests, 1, "->A1h(", "->A1i("),
])
def test_458_patch_rejects_drift_without_mutation(tmp_path, name, fixture, index, old, new):
    path = fixture(tmp_path)[index]
    source = path.read_text()
    assert old in source
    path.write_text(source.replace(old, new))
    before = snapshot(tmp_path)
    with pytest.raises(PATCHES[name]["PatchMismatch"]):
        PATCHES[name]["patch"](tmp_path)
    assert snapshot(tmp_path) == before


def test_notification_prompt_patch(tmp_path):
    path = put(tmp_path, "X/03FF.smali", """.class public final LX/03FF;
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
    assert "return v0" in path.read_text()
