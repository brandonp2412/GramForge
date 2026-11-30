"""Small synthetic 457 contracts; no stock APK or proprietary method bodies."""
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PATCHES = {name: runpy.run_path(str(ROOT / "tools" / ("patch-" + name + ".py")))
           for name in ("reels-actions", "reels-not-interested", "comment-filter", "message-requests-link")}


def put(root, name, text):
    path = root / "smali_classes29" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def snapshot(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*.smali")}


def reels_actions(root):
    entries = [
        ("A0K", "(LX/0N57;LX/0Nai;JJZ)LX/021m;", "new-instance v1, LX/021m;"),
        ("A0B", "(LX/0N57;JJ)LX/00pN;", "const v17, 0x7f0b3610"),
        ("A0L", "(LX/0N57;JJ)LX/01H6;", "new-instance v1, LX/01H6;"),
        ("A0C", "(LX/0N57;JJ)LX/00pN;", 'const-string v12, "save_count"\n    const v18, 0x7f0b38ec'),
    ]
    methods = [f".method private final {n}{d}\n    .locals 25\n    {marker}\n    return-object v1\n.end method"
               for n, d, marker in entries]
    calls = [f"    invoke-direct {{v7}}, LX/01F1;->{n}{d}\n    move-result-object v0\n"
             "    invoke-virtual {v6, v0}, LX/00pj;->A00(LX/07e1;)V" for n, d, _ in entries]
    owner = put(root, "X/01F1.smali", ".class public final LX/01F1;\n" + "\n".join(methods)
                + '\n.method public final A0p(LX/01Ny;)LX/07e1;\n    .locals 12\n'
                '    const-string v1, "clips_ufi_more_button_component"\n' + "\n".join(calls)
                + "\n    return-object v6\n.end method\n")
    builder = put(root, "X/00pj.smali", """.class public final LX/00pj;
.method public final A00(LX/07e1;)V
    .locals 1
    if-eqz p1, :done
    invoke-interface {v0, p1}, Ljava/util/List;->add(Ljava/lang/Object;)Z
    :done
    return-void
.end method
""")
    return owner, builder


def reels_not_interested(root):
    owner = put(root, "X/01F1.smali", """.class public final LX/01F1;
.method public static final A0F(LX/0N57;LX/01F1;Ljava/lang/Integer;Ljava/lang/String;Lkotlin/jvm/functions/Function1;JJZZ)LX/04Pb;
    .locals 21
    const-string v1, "clips_ufi_more_button_component"
    iget-object v12, v8, LX/01F1;->A04:LX/0MrB;
    move-result-object v5
    const v0, 0x7f08118f

    if-eqz v2, :cond_6

    const v0, 0x7f08118c

    :cond_6
    const v0, 0x7f135ba6

    invoke-static {v9, v0}, LX/01x4;->A0O(LX/0eum;I)Ljava/lang/String;

    move-result-object v0
    return-object v0
.end method
""")
    callback = put(root, "X/0E3I.smali", """.class public final LX/0E3I;
.method public static A05(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
    .locals 3
    const v0, 0x3c00c
    check-cast v2, LX/01F1;
    iget-object v0, v2, LX/01F1;->A04:LX/0MrB;

    invoke-interface {v0}, LX/0MrB;->CXq()LX/075A;

    move-result-object v2

    invoke-interface {v0}, LX/0MrB;->CXs()LX/0Ddj;

    move-result-object v1

    invoke-virtual {p1}, LX/00oB;->A00()Landroid/view/View;

    move-result-object v0

    invoke-virtual {p0, v0, v2, v1}, LX/0Cfu;->A01(Landroid/view/View;LX/075A;LX/0Ddj;)V
    return-object v0
.end method
""")
    return owner, callback


def comment_filter(root):
    p = PATCHES["comment-filter"]
    row = put(root, "X/0ENO.smali", """.class public final LX/0ENO;
.method public static final A00(LX/1ANm;LX/031k;LX/0DfA;LX/0Cvj;LX/0eyn;LX/0Dtj;IIZZZZZ)V
    .locals 57
    const v0, 0x2a42899e
    move-object/from16 v5, p2

    invoke-static {v5, v11}, LX/01Gs;->A0Y(Ljava/lang/Object;I)V

    const/4 v14, 0x1
    invoke-interface {v0, v1}, LX/1ANm;->Hql(I)V
    iget-object v7, v5, LX/0DfA;->A0P:Ljava/lang/String;
    return-void
.end method
""")
    model = put(root, "com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali",
                ".class public final Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;\n"
                + p["MODEL_457_SIGNATURE"] + "\n    .locals 69\n" + p["MODEL_457_ANCHOR"]
                + "\n    return-object v2\n.end method\n")
    display1 = put(root, "X/0DeA.smali",
                   "    iget-object v1, v1, LX/0DCZ;->A0C:Ljava/util/List;\n\n"
                   "    move-object/from16 v84, v1")
    display2 = put(root, "X/0Dfg.smali",
                   "    iget-object v1, v0, LX/0DCZ;->A0C:Ljava/util/List;\n\n"
                   "    invoke-static {v1}, LX/02gF;->A03(Ljava/lang/Iterable;)LX/02gK;")
    return row, model, display1, display2


def message_requests(root):
    controller = put(root, "X/01Mn.smali", """.class public final LX/01Mn;
.field public static final __redex_internal_original_name:Ljava/lang/String; = "DirectInboxFragment"
.method public final onCreateView(Landroid/view/LayoutInflater;Landroid/view/ViewGroup;Landroid/os/Bundle;)Landroid/view/View;
    .locals 3
    iget-object v2, v2, LX/01Mn;->A0S:Landroid/view/View;
    return-object v2
.end method
""")
    compose = put(root, "X/0bES.smali", """.class public final LX/0bES;
.method public static final A01(LX/1ANm;LX/02TB;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;I)V
    .locals 16
    const-string v0, "Messages"
    const-string v1, "header_action_button"
    iget-object v2, v6, LX/02TB;->A02:Ljava/lang/String;
    invoke-static/range {v10 .. v15}, LX/05bK;->A1f(LX/1ANm;LX/031k;LX/05Zz;Ljava/lang/String;J)V
    return-void
.end method
.method public static final A03(LX/1ANm;LX/02TB;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function1;I)V
    .locals 16
    const-string v5, "header_action_button"
    invoke-static/range {v8 .. v14}, LX/05bK;->A0f(LX/1ANm;LX/031k;LX/05Zz;LX/05VA;Ljava/lang/String;J)V
    return-void
.end method
""")
    return controller, compose


@pytest.mark.parametrize("name,fixture,checks", [
    ("reels-actions", reels_actions, [(0, "const/4 v0, 0x0", 4)]),
    ("reels-not-interested", reels_not_interested, [(0, '"Not interested"', 1), (1, "NotInterestedTapper;->schedule", 1), (1, "if-nez v1, :gramforge_original_more", 1)]),
    ("comment-filter", comment_filter, [(0, "CommentListFilter;->shouldHideRow", 1), (1, "CommentListFilter;->filter", 1), (2, "CommentListFilter;->filter", 1), (3, "CommentListFilter;->filter", 1)]),
    ("message-requests-link", message_requests, [(0, "DirectRequestsHeaderFilter;->install", 1), (1, "Requests header action hidden", 2), (1, '"Messages"', 1)]),
])
def test_457_patch_contract(tmp_path, name, fixture, checks):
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
        assert "LX/0DfA;->A0P:Ljava/lang/String;" in helper
        assert "LX/0DfA;->A0U:Ljava/lang/String;" in helper
        assert "LX/0DfA;->A0T:Ljava/lang/String;" not in helper
    if name == "reels-not-interested":
        assert "if-nez v4, :gramforge_ad_more" in paths[0].read_text()
        assert paths[1].read_text().count("LX/0Cfu;->A01(") == 1


@pytest.mark.parametrize("name,fixture,index,old,new", [
    ("reels-actions", reels_actions, 0, "0x7f0b3610", "0x7f0b1234"),
    ("reels-actions", reels_actions, 1, "if-eqz p1", "if-nez p1"),
    ("reels-not-interested", reels_not_interested, 0, "0x7f08118f", "0x7f080001"),
    ("reels-not-interested", reels_not_interested, 1, "->A01(", "->A02("),
    ("comment-filter", comment_filter, 0, "->A0P:", "->A0T:"),
    ("comment-filter", comment_filter, 3, "->A0C:", "->A0D:"),
    ("message-requests-link", message_requests, 0, "->A0S:", "->A0T:"),
    ("message-requests-link", message_requests, 1, "->A0f(", "->A0g("),
])
def test_457_patch_rejects_drift_without_mutation(tmp_path, name, fixture, index, old, new):
    path = fixture(tmp_path)[index]
    source = path.read_text()
    assert old in source
    path.write_text(source.replace(old, new))
    before = snapshot(tmp_path)
    with pytest.raises(PATCHES[name]["PatchMismatch"]):
        PATCHES[name]["patch"](tmp_path)
    assert snapshot(tmp_path) == before
