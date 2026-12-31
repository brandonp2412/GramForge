"""The patches must find their targets whatever Instagram's build renames.

Every obfuscated class, member and resource ID in the fixture is random, so a
test only passes when the patch works from structure. The code shapes follow
real releases but contain no stock method bodies.
"""
import random
import re
import runpy
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ORDER = ("reels-actions", "reels-not-interested", "comment-filter", "message-requests-link", "notification-prompts")
PATCHES = {name: runpy.run_path(str(ROOT / f"tools/patch-{name}.py")) for name in ORDER}
SESSION = "Lcom/instagram/common/session/UserSession;"
F0, F1 = "Lkotlin/jvm/functions/Function0;", "Lkotlin/jvm/functions/Function1;"
STR, LIST = "Ljava/lang/String;", "Ljava/util/List;"


class App:
    """A tiny decoded APK with freshly obfuscated names."""

    def __init__(self, root, seed, boolean_gate=False, pooled=False, boxed_state=False):
        self.root, self.random = root, random.Random(seed)
        self.used = set()
        self.boolean_gate, self.pooled, self.boxed_state = boolean_gate, pooled, boxed_state
        self.ids = {}
        for kind, name in (("id", "clips_ufi_more_button_component"), ("id", "save_count"), ("id", "repost_count"),
                           ("drawable", "instagram_more_vertical_outline_44"),
                           ("drawable", "instagram_eye_off_pano_outline_24")):
            self.ids[name] = f"0x7f{8 if kind == 'drawable' else 11:02x}{self.random.randrange(0x1000, 0xffff):04x}"
        kinds = {n: "drawable" if n.startswith("instagram") else "id" for n in self.ids}
        table = root / "res/values/public.xml"
        table.parent.mkdir(parents=True)
        table.write_text("<resources>\n" + "".join(
            f'    <public type="{kinds[n]}" name="{n}" id="{i}" />\n' for n, i in self.ids.items()) + "</resources>\n")
        self.reels()
        self.comments()
        self.inbox()
        self.notifications()

    def cls(self):
        return f"LX/{self.name(4)};"

    def name(self, length=3):
        while True:
            value = "".join(self.random.choices("0123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghjk", k=length))
            if value.lower() not in self.used and not value.isdigit():
                self.used.add(value.lower())
                return "0" + value if length == 4 else "A" + value

    def put(self, descriptor, body, dex=None, flags="public final"):
        dex = dex or self.random.randrange(2, 30)
        path = self.root / f"smali_classes{dex}/{descriptor[1:-1]}.smali"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f".class {flags} {descriptor}\n.super Ljava/lang/Object;\n\n{body}\n")
        return path

    def reels(self):
        (rail, state, media, ctx, button, lists, child, listener, event, util, tag, save, repost, text) = (
            self.cls() for _ in range(14))
        st, ad, getter, view, append, more, click = (self.name() for _ in range(7))
        fsave, frepost, fsavec, frepostc = (self.name() for _ in range(4))
        ids = self.ids
        self.rail_class, self.ad, self.media = rail, ad, media

        def factory(name, params, returns, extra):
            return (f".method private final {name}({params}){returns}\n    .locals 9\n\n    new-instance v3, {returns}\n\n"
                    f"{extra}    return-object v3\n.end method\n")

        def add(name, params, returns):
            return (f"    invoke-direct/range {{v1 .. v6}}, {rail}->{name}({params}){returns}\n\n    move-result-object v0\n\n"
                    f"    invoke-virtual {{v5, v0}}, {lists}->{append}({child})V\n\n")

        count = f"{ctx}JJ"
        sig = f"{ctx}{rail}Ljava/lang/Integer;{STR}{F1}JJZZ"
        rows = (add(frepost, f"{ctx}JJZ", repost) + add(frepostc, count, text)
                + add(fsave, count, save) + add(fsavec, count, text))
        self.rail = self.put(rail, f"""
.field public final {self.name()}:Lcom/instagram/clips/intf/ClipsViewerConfig;

.field public final {st}:{state}

.field public final {click}:{F1}

.method public constructor <init>({state})V
    .locals 2

    invoke-direct {{p0}}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, {rail}->{st}:{state}

    const/16 v1, 0x{self.random.randrange(16, 99):x}

    new-instance v0, {listener}

    invoke-direct {{v0, p0, v1}}, {listener}-><init>(Ljava/lang/Object;I)V

    iput-object v0, p0, {rail}->{click}:{F1}

    return-void
.end method

{factory(frepost, f"{ctx}JJZ", repost, "")}
{factory(frepostc, count, text, f"    const v7, {ids['repost_count']}    # 1.85E38f{chr(10)}{chr(10)}")}
{factory(fsave, count, save, "")}
{factory(fsavec, count, text, f"    const v7, {ids['save_count']}{chr(10)}{chr(10)}")}
.method public static final {more}({sig}){button}
    .locals 14

    iget-object v12, v8, {rail}->{st}:{state}

    invoke-interface {{v12}}, {state}->{getter}(){media}

    move-result-object v7

    const v0, 0x7f13{self.random.randrange(4096, 65535):04x}

    invoke-static {{v9, v0}}, {util}->A01({ctx}I){STR}

    move-result-object v0

    invoke-static {{v1, v0}}, {util}->A02({tag}Ljava/lang/CharSequence;){tag}

    move-result-object v1

    const v0, {ids['clips_ufi_more_button_component']}

    iget-boolean v0, v7, {media}->{ad}:Z

    if-eqz v0, :cond_5

    sget-object v0, {tag}->A00:{tag}

    invoke-static {{v0}}, {util}->A03({tag})Landroid/util/SparseArray;

    move-result-object v0

    :cond_5
    const v0, {ids['instagram_more_vertical_outline_44']}

    if-eqz v2, :cond_6

    const v0, 0x7f080001

    :cond_6
    invoke-static {{v9, v0}}, {util}->A04({ctx}I)Landroid/graphics/drawable/Drawable;

    return-object v0
.end method

.method public final A0o({ctx}){child}
    .locals 14

{rows}    iget-object v4, v2, {rail}->{click}:{F1}

    invoke-static/range {{v1 .. v10}}, {rail}->{more}({sig}){button}

    move-result-object v0

    return-object v0
.end method
""")
        self.put(state, "", flags="public interface abstract")
        self.put(media, f".field public {ad}:Z")
        self.put(event, f".method public final {view}()Landroid/view/View;\n    .locals 1\n    return-object v0\n.end method")
        self.put(listener, f""".method public final invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 4

    check-cast p1, {event}

    invoke-virtual {{p1}}, {event}->{view}()Landroid/view/View;

    return-object v0
.end method
""")
        self.lists = self.put(lists, f""".method public final {append}({child})V
    .locals 1

    if-eqz p1, :cond_0

    invoke-interface {{v0, p1}}, {LIST}->add(Ljava/lang/Object;)Z

    :cond_0
    return-void
.end method
""")

    def comments(self):
        sheet, row, composer, modifier, other, choice, handle = (self.cls() for _ in range(7))
        rows, more, state, translation, text, shown, unrelated = (self.name() for _ in range(7))
        kind = "Ljava/lang/Integer;" if self.boxed_state else choice
        self.text, self.translation, self.row = text, translation, row
        self.put(sheet, f".field public {rows}:{LIST}\n\n.field public {more}:{LIST}")
        self.put(choice, "")
        self.put(row, f".field public final {state}:{kind}\n\n.field public final {text}:{STR}\n\n"
                      f".field public final {unrelated}:{STR}\n\n.field public final {translation}:{STR}")
        store = f"    iput-object v1, v2, {sheet}->{rows}:{LIST}\n"
        model = "Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel"
        self.row_models = self.put(model + "$rowModels$1;", f""".method public final invoke(Ljava/lang/Object;)Ljava/lang/Object;
    .locals 12

    instance-of v1, v0, {sheet}

    iget-object v2, v0, {sheet}->{rows}:{LIST}

    instance-of v1, v11, {row}

    iget-object v1, v0, {sheet}->{more}:{LIST}

    iput-object v9, v0, {sheet}->{rows}:{LIST}

    iput-object v9, v0, {sheet}->{more}:{LIST}

    return-object v0
.end method
""")
        self.model = self.put(model + ";", f""".method public final A01()V
    .locals 5

{store}
{store}
    return-void
.end method
""")
        self.composable = self.put(handle, f""".method public static final A01({composer}{modifier}{row}{other}{F0}IIZZZZZ)V
    .locals 60
    .param p0    # {composer}
        .annotation build Landroidx/Foo;
        .end annotation
    .end param

    const v0, 0x12345678

    iget-object v0, v2, {row}->{state}:{kind}

    move-object/from16 v56, v0

    sget-object v4, {choice}->{shown}:{kind}

    if-ne v0, v4, :cond_7f

    iget-object v0, v2, {row}->{translation}:{STR}

    :goto_9
    return-void

    :cond_7f
    iget-object v0, v2, {row}->{text}:{STR}

    goto/16 :goto_9
.end method
""", flags="public abstract")

    def inbox(self):
        composer, modifier, draw, style, model = (self.cls() for _ in range(5))

        def action(name, params, call):
            return f""".method public static final {name}({composer}{model}{params}I)V
    .locals 20

    const-string v0, "header_action_button"

    invoke-static {{v1, v0}}, {style}->A00({modifier}{STR}){modifier}

{call}

    return-void
.end method
"""
        self.draws = [f"    invoke-static/range {{v9 .. v14}}, {draw}->{self.name()}({composer}{modifier}{s}{STR}J)V"
                      for s in (style, style + self.cls())]
        self.header = self.put(self.cls(), action("A01", F0 + F0, self.draws[0]) + "\n" + action("A03", F0 + F1, self.draws[1]))
        self.fragment = self.put(self.cls(), """.field public static final __redex_internal_original_name:Ljava/lang/String; = "DirectInboxFragment"

.method public final onCreateView(Landroid/view/LayoutInflater;Landroid/view/ViewGroup;Landroid/os/Bundle;)Landroid/view/View;
    .locals 30

    if-eqz v0, :cond_0

    return-object v2

    :cond_0
    return-object v1
.end method
""")

    def notifications(self):
        names = ["preference_has_allowed_push_system_dialog", "preference_has_asked_push_permission_recently_in_nux"]
        pool = self.cls()
        start = self.random.randrange(16, 4096)
        cases = "\n\n".join(f'    :pswitch_{i}\n    const-string/jumbo p0, "{n}"\n\n    return-object p0' for i, n in enumerate(names))
        self.put(pool, f""".method public static A00(I)Ljava/lang/String;
    .locals 0

    packed-switch p0, :pswitch_data_0

{cases}

    :pswitch_data_0
    .packed-switch 0x{start:x}
        :pswitch_0
        :pswitch_1
    .end packed-switch
.end method
""")
        loads = "\n\n".join(
            f"    const/16 v0, 0x{start + i:x}\n\n    invoke-static {{v0}}, {pool}->A00(I){STR}\n\n    move-result-object v0"
            if self.pooled else f'    const-string v0, "{n}"' for i, n in enumerate(names))
        head = (f".method public static final A01(Landroid/content/Context;{SESSION}{STR})Z" if self.boolean_gate else
                f".method public final A01(Landroid/app/Activity;Landroid/view/View;{SESSION}{STR})V")
        end = "    return v2" if self.boolean_gate else "    return-void"
        self.gate = self.put(self.cls(), f'{head}\n    .locals 5\n\n{loads}\n\n    const-string v0, "direct_inbox"\n\n{end}\n.end method')
        # Reads the same preferences for bookkeeping; must be left alone.
        self.bookkeeping = self.put(self.cls(), f".method public final A06()V\n    .locals 5\n\n{loads}\n\n    return-void\n.end method")


def tree(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*.smali")}


def edit(path, old, new, count=1):
    source = path.read_text()
    assert old in source
    path.write_text(source.replace(old, new, count))


VARIANTS = [{"seed": 1}, {"seed": 2, "boolean_gate": True}, {"seed": 3, "pooled": True}, {"seed": 4, "boxed_state": True}]


@pytest.mark.parametrize("options", VARIANTS, ids=str)
def test_every_patch_applies_in_build_order(tmp_path, options):
    app = App(tmp_path, **options)
    untouched = app.bookkeeping.read_bytes()
    before = tree(tmp_path)
    for name in ORDER:
        assert PATCHES[name]["patch"](tmp_path, check=True)
    assert tree(tmp_path) == before, "--check must not write"
    for name in ORDER:
        assert PATCHES[name]["patch"](tmp_path)

    rail = app.rail.read_text()
    assert rail.count("const/4 v0, 0x0\n\n    return-object v0") == 4
    assert app.ids["save_count"] not in rail and app.ids["repost_count"] not in rail
    # Icon, label and listener are each routed through the helper once, with the media register.
    assert re.search(rf"invoke-static \{{v0, v7\}}, Lcom/gramforge/ReelsMore;->icon\(I{app.media}\)I\n\n    move-result v0", rail)
    assert re.search(r"invoke-static \{v0, v7\}, Lcom/gramforge/ReelsMore;->label\(", rail)
    assert rail.index("->wrap(") < rail.index("iput-object v0, p0")
    more = next(tmp_path.glob("smali*/com/gramforge/ReelsMore.smali")).read_text()
    assert more.count(f"{app.media}->{app.ad}:Z") == 3
    assert f"const p0, {app.ids['instagram_eye_off_pano_outline_24']}" in more
    assert "{" + "owner" not in more

    filters = next(tmp_path.glob("smali*/com/gramforge/CommentListFilter.smali")).read_text()
    original = filters.index("\n    :original")
    assert filters.index(f"->{app.translation}:") < original < filters.index(f"->{app.text}:")
    assert app.model.read_text().count("CommentListFilter;->store(") == 2
    assert app.row_models.read_text().count("CommentListFilter;->store(") == 1
    composable = app.composable.read_text()
    assert composable.index(".end param") < composable.index("shouldHideRow") < composable.index("const v0, 0x12345678")

    assert not any(draw in app.header.read_text() for draw in app.draws)
    assert app.fragment.read_text().count("DirectRequestsHeaderFilter;->install(") == 2
    gate = app.gate.read_text()
    assert "GramForge notification prompts suppressed" in gate and "direct_inbox" not in gate
    assert app.bookkeeping.read_bytes() == untouched


@pytest.mark.parametrize("name", ORDER)
def test_second_application_is_refused(tmp_path, name):
    App(tmp_path, seed=5)
    PATCHES[name]["patch"](tmp_path)
    once = tree(tmp_path)
    with pytest.raises(PATCHES[name]["PatchMismatch"]):
        PATCHES[name]["patch"](tmp_path)
    assert tree(tmp_path) == once


def swap_button_order(app):
    source = app.rail.read_text()
    adds = re.findall(r"    invoke-direct/range [^\n]+\n\n    move-result-object v0\n\n    invoke-virtual [^\n]+\n\n", source)
    app.rail.write_text(source.replace(adds[1] + adds[2], adds[2] + adds[1]))


DRIFT = {
    "null child is no longer skipped": ("reels-actions", lambda a: edit(a.lists, "if-eqz p1, :cond_0", "nop")),
    "buttons and counts are reordered": ("reels-actions", swap_button_order),
    "two action rails": ("reels-actions", lambda a: a.put(a.cls(), a.rail.read_text())),
    "count resource is gone": ("reels-actions", lambda a: edit(a.root / "res/values/public.xml", "save_count", "saves")),
    "sponsored check is gone": ("reels-not-interested", lambda a: edit(a.rail, f"->{a.ad}:Z", "->A00:I")),
    "media register is reused": ("reels-not-interested", lambda a: edit(a.rail, "    const v0, 0x7f080001", "    const v7, 0x1\n\n    const v0, 0x7f080001")),
    "listener is stored elsewhere": ("reels-not-interested", lambda a: edit(a.rail, "invoke-direct {v0, p0, v1}", "invoke-direct {v0, v1, p0}")),
    "media is not public": ("reels-not-interested", lambda a: edit(next(a.root.glob(f"smali*/{a.media[1:-1]}.smali")), ".class public final", ".class final")),
    "translation choice is gone": ("comment-filter", lambda a: edit(a.composable, "if-ne", "if-eq")),
    "two text choices disagree": ("comment-filter", lambda a: a.put(a.cls(), a.composable.read_text().replace(a.text, a.translation).replace("A01(", "A02("))),
    "row composable changed": ("comment-filter", lambda a: edit(a.composable, "IIZZZZZ)V", "II)V")),
    "row model class moved": ("comment-filter", lambda a: a.row_models.unlink()),
    "requests text call changed": ("message-requests-link", lambda a: edit(a.header, "Ljava/lang/String;J)V", "Ljava/lang/String;I)V")),
    "third header action": ("message-requests-link", lambda a: a.header.write_text(a.header.read_text() + a.header.read_text())),
    "inbox renamed": ("message-requests-link", lambda a: edit(a.fragment, "DirectInboxFragment", "Inbox")),
    "prompt decision is gone": ("notification-prompts", lambda a: edit(a.gate, "direct_inbox", "elsewhere")),
}


@pytest.mark.parametrize("case", DRIFT)
def test_changed_code_stops_the_build_without_edits(tmp_path, case):
    name, change = DRIFT[case]
    change(App(tmp_path, seed=6))
    before = tree(tmp_path)
    with pytest.raises(PATCHES[name]["PatchMismatch"]):
        PATCHES[name]["patch"](tmp_path)
    assert tree(tmp_path) == before


def test_register_writes_count_wide_pairs():
    writes = PATCHES["reels-not-interested"]["writes"]
    body = "    move-result-object v7\n    const-wide/16 v6, 0x0\n    iput-object v7, p0, LX/a;->b:I\n    add-int/lit8 v7, v1, 0x1\n    add-long/2addr v6, v2\n    if-eqz v7, :a\n"
    assert writes(body, "v7") == 4
    assert writes(body, "v6") == 2


def test_not_interested_menu_is_hidden_before_it_is_drawn():
    """The tapper must hide Instagram's menu in a pre-draw pass, not poll after it shows."""
    module = PATCHES["reels-not-interested"]
    shipped = sorted(p.name for p in Path(module["ASSETS"]).glob("NotInterestedTapper*.smali"))
    assert shipped == sorted(module["TAPPER"])
    session = (Path(module["ASSETS"]) / "NotInterestedTapper$Session.smali").read_text()
    assert ".implements Landroid/view/ViewTreeObserver$OnPreDrawListener;" in session
    assert "Landroid/view/ViewTreeObserver;->addOnPreDrawListener" in session
    assert "Landroid/view/View;->setAlpha(F)V" in session
    source = (ROOT / "tools/android/NotInterestedTapper.java").read_text()
    assert "implements ViewTreeObserver.OnPreDrawListener" in source
