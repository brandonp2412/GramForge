#!/usr/bin/env python3
"""Hide formulaic Instagram comments, including spam, bait and stock reactions.

The on-device matcher keeps no personal data and makes no network calls.
It filters the whole Compose CommentRow (including replies and action buttons).
The obfuscated renderer and model field are verified before modifying an APK.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path


class PatchMismatch(Exception):
    pass


MARKER = "com.instagram.comments.mvvm.view.compose.CommentRow (CommentRow.kt:"
METHOD_HEADER = (
    ".method public static final "
    "A00(LX/1BaO;LX/05n4;LX/0Il1;LX/0Hxu;LX/0iom;LX/0Hes;IIZZZZZ)V"
)
MODEL_FIELD = "LX/0Il1;->A0O:Ljava/lang/String;"
NEW_METHOD_HEADER = (
    ".method public static final "
    "A00(LX/14xx;LX/03Um;LX/0JBJ;LX/0INL;LX/0loo;LX/0ICJ;IIZZZZZ)V"
)
NEW_MODEL_FIELD = "LX/0JBJ;->A0O:Ljava/lang/String;"
RUNTIME_CLASS = "Lcom/gramforge/CommentFilter;"
ANCHOR = (
    "    invoke-static {v5, v10}, LX/00d6;->A0V(Ljava/lang/Object;I)V\n\n"
    "    const/4 v14, 0x1"
)
METHOD_RE = re.compile(r"(?ms)^\.method [^\n]+\n.*?^\.end method")

# The exact phrases are intentionally broad: this is a *personal* high-noise
# filter, not a moderation decision about what other people are allowed to say.
SPAM_PHRASES = (
    r"\b(?:your (?:instagram )?page|"
    r"promote (?:it|this) on|send (?:pic|picture|it) (?:on|to)|"
    r"dm (?:it on|to collab|(?:me )?for (?:promos?|promotions?|collabs?|collaborations?))|"
    r"(?:grow|boost|increase) your (?:page|account|followers)|"
    r"(?:buy|free|get more) followers|follow for follow|like for like|"
    r"link in (?:my|your|the) bio|check (?:out )?(?:my|our) (?:profile|bio|story)|"
    r"(?:visit|click) (?:my|our) (?:profile|page)|see my story|"
    r"claim your (?:prize|reward)|you (?:have|ve) been selected|"
    r"congratulations you won|(?:guaranteed|daily) (?:profit|returns?)|"
    r"(?:forex|crypto|bitcoin) (?:mentor|expert|investment)|"
    r"recover your (?:funds|account)|recovery expert|"
    r"your (?:page|account) (?:will be|has been) (?:disabled|suspended|restricted)|"
    r"verify your (?:page|account)|copyright violation|"
    r"(?:watch|view) my (?:story|profile)|(?:onlyfans|linktree) (?:in|on) (?:my )?bio|"
    r"message (?:me|us) (?:for|on) (?:whatsapp|telegram)|"
    r"official support team|"
    r"click (?:the|this|my) link|"
    r"check out (?:my|our) page)\b"
)

GENERIC_EXACT = (
    "lol", "lmao", "lmfao", "rofl", "haha", "hahaha", "hehe", "omg",
    "wtf", "bro", "bruh", "fr", "real", "facts", "same", "agreed",
    "true", "exactly", "wow", "nice", "amazing", "awesome",
    "beautiful", "cute", "cool", "slay", "iconic", "ate", "legend",
    "legendary", "incredible", "perfect", "fire", "first", "second",
    "third", "this", "yes", "no", "yep", "nah", "no way", "love it",
    "love this", "i love this", "so funny", "so good", "so true",
    "this is so true", "great content", "well said", "good job",
    "keep going", "keep it up", "i agree", "this made my day",
    "made my day", "this is gold", "this is crazy",
    "this is hilarious", "i cant stop laughing",
    "i can t stop laughing", "too funny", "i m dead", "im dead",
    "dead", "crying", "literally crying", "this wins the internet",
    "i needed this today", "facts bro", "so relatable", "relatable",
    "same energy", "the best", "great post", "great video", "great reel",
    "funny", "hilarious", "bro understood the assignment",
    "who let bro cook", "i can t unsee this",
    "the comments never disappoint", "this comment section",
    "what page is this", "you re on my page",
    "this is a masterpiece", "my favorite", "my favourite",
    "you win", "i am crying", "im crying", "i m crying",
    "literally me", "thats me", "that s me", "this is me",
    "i feel attacked", "i feel called out", "not me", "deadass",
)
GENERIC_EXACT_PATTERN = (
    r"^(?:" + "|".join(re.escape(phrase) for phrase in GENERIC_EXACT) + r")$"
)

# These are only stock sentence *shapes*. A punchline with additional original
# detail (e.g. "the pigeon is invoicing the sky") stays visible.
GENERIC_TEMPLATES = (
    r"^(?:"
    r"(?:your (?:(?:instagram )?(?:page|profile|posts?|reels?|videos?|pictures?|"
    r"content|photos?)|profile picture)|this|that|it|these|you)"
    r" (?:is|are|was|were|looks?|seems?)"
    r" (?:(?:so|very|really|absolutely|literally|too|super) )?"
    r"(?:funny|hilarious|crazy|amazing|great|good|beautiful|cute|wild|"
    r"iconic|perfect|awesome|incredible|cool|insane|fire|the best|accurate)"
    r"|(?:that s|it s|this is|that is) (?:so |very |really )?"
    r"(?:funny|hilarious|crazy|amazing|good|beautiful|awesome|perfect|iconic|insane)"
    r"|(?:nice|great|amazing|awesome|beautiful|funny|cool|perfect)"
    r" (?:video|reel|post|content|pic|picture|photo|work|job|one|stuff|edit|page)"
    r"|(?:do (?:you|u) accept|(?:can|could|would) (?:you|u)"
    r" (?:dm|send|share)|(?:dm|message|inbox) me|"
    r"(?:congratulations|congrats) (?:on|to|you)|"
    r"anyone else|who else|is it just me|"
    r"does anyone (?:else |know|remember)|"
    r"when (?:you|u) (?:realize|realise|remember)|"
    r"how (?:is|are) (?:this|these|you) (?:so|even)|"
    r"why (?:is|are) (?:this|these|you) (?:so|even)|"
    r"i (?:can t|cant|cannot) (?:stop|believe|wait)|"
    r"i (?:love|adore|enjoy) (?:your|this|that|these)|"
    r"you(?: re| are)? (?:so |very |literally )?(?:funny|amazing|awesome|cute|beautiful|hilarious)|"
    r"what (?:camera|app|filter) (?:do|did) (?:you|u) (?:use|have)|"
    r"where (?:is|was) (?:this|that) (?:filmed|taken|from)|"
    r"if (?:you|you re|you are) reading this|"
    r"the algorithm brought me here|here from|first to comment|"
    r"please follow|follow me|like this comment|can we appreciate|"
    r"let s take a moment|where can i get|how can i get)"
    r"(?: .*)?"
    r")$"
)

INVESTMENT_BAIT = (
    r"^(?=.*\b(?:bitcoin|crypto|forex|investment|trading|dogecoin|btc)\b)"
    r"(?=.*\b(?:profit|returns?|earn|earned|made|double|guaranteed|"
    r"invest|invested|money|mentor|expert|dm|whatsapp)\b).*$"
)

PATTERNS = (
    SPAM_PHRASES,
    GENERIC_EXACT_PATTERN,
    GENERIC_TEMPLATES,
    INVESTMENT_BAIT,
)
NEW_ANCHOR = (
    "    invoke-static {v5, v8}, LX/00f5;->A0W(Ljava/lang/Object;I)V\n\n"
    "    const/4 v14, 0x1"
)
PROFILES = (
    (METHOD_HEADER, MODEL_FIELD, ANCHOR,
     "invoke-interface {v0, v1}, LX/1BaO;->Hg2(I)V"),
    (NEW_METHOD_HEADER, NEW_MODEL_FIELD, NEW_ANCHOR,
     "invoke-interface {v0, v1}, LX/14xx;->HgJ(I)V"),
)
HOOK = (
    "    # gramforge: hide formulaic comment rows before Compose opens a group.\n"
    f"    iget-object v0, v5, {MODEL_FIELD}\n\n"
    f"    invoke-static {{v0}}, {RUNTIME_CLASS}->shouldHide(Ljava/lang/String;)Z\n\n"
    "    move-result v0\n\n"
    "    if-eqz v0, :gramforge_comment_visible\n\n"
    "    return-void\n\n"
    "    :gramforge_comment_visible\n\n"
)


def normalize_comment(comment: str) -> str:
    """Python reference for the same normalization emitted in the Smali helper."""
    value = unicodedata.normalize("NFKC", comment).lower()
    return " ".join("".join(
        char if unicodedata.category(char)[0] in ("L", "N") else " "
        for char in value
    ).split())


def should_hide(comment: str | None) -> bool:
    """Reference behavior for fixture and false-positive testing."""
    if comment is None:
        return False
    normalized = normalize_comment(comment)
    return not normalized or any(re.search(pattern, normalized) for pattern in PATTERNS)


def runtime_smali() -> str:
    fields = "".join(
        f".field private static final A{index:02d}:Ljava/util/regex/Pattern;\n"
        for index in range(len(PATTERNS))
    )
    setup = ""
    checks = ""
    for index, pattern in enumerate(PATTERNS):
        field = f"A{index:02d}"
        setup += (
            f"    const-string v0, {json.dumps(pattern, ensure_ascii=True)}\n\n"
            "    invoke-static {v0}, Ljava/util/regex/Pattern;->compile(Ljava/lang/String;)Ljava/util/regex/Pattern;\n\n"
            "    move-result-object v0\n\n"
            f"    sput-object v0, {RUNTIME_CLASS}->{field}:Ljava/util/regex/Pattern;\n\n"
        )
        checks += (
            f"    sget-object v1, {RUNTIME_CLASS}->{field}:Ljava/util/regex/Pattern;\n\n"
            "    invoke-virtual {v1, v0}, Ljava/util/regex/Pattern;->matcher(Ljava/lang/CharSequence;)Ljava/util/regex/Matcher;\n\n"
            "    move-result-object v1\n\n"
            "    invoke-virtual {v1}, Ljava/util/regex/Matcher;->find()Z\n\n"
            "    move-result v1\n\n"
            "    if-nez v1, :gramforge_hide\n\n"
        )
    return (
        f".class public final {RUNTIME_CLASS}\n"
        ".super Ljava/lang/Object;\n\n"
        f"{fields}\n"
        ".method static constructor <clinit>()V\n"
        "    .locals 1\n\n"
        f"{setup}"
        "    return-void\n"
        ".end method\n\n"
        ".method public static shouldHide(Ljava/lang/String;)Z\n"
        "    .locals 3\n\n"
        "    if-eqz p0, :gramforge_visible\n\n"
        "    sget-object v1, Ljava/text/Normalizer$Form;->NFKC:Ljava/text/Normalizer$Form;\n\n"
        "    invoke-static {p0, v1}, Ljava/text/Normalizer;->normalize(Ljava/lang/CharSequence;Ljava/text/Normalizer$Form;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    sget-object v1, Ljava/util/Locale;->ROOT:Ljava/util/Locale;\n\n"
        "    invoke-virtual {v0, v1}, Ljava/lang/String;->toLowerCase(Ljava/util/Locale;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        f'    const-string v1, {json.dumps(r"[^\p{L}\p{N}]+")}\n\n'
        '    const-string v2, " "\n\n'
        "    invoke-virtual {v0, v1, v2}, Ljava/lang/String;->replaceAll(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {v0}, Ljava/lang/String;->trim()Ljava/lang/String;\n\n"
        "    move-result-object v0\n\n"
        "    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z\n\n"
        "    move-result v1\n\n"
        "    if-nez v1, :gramforge_hide\n\n"
        f"{checks}"
        "    :gramforge_visible\n"
        "    const/4 v0, 0x0\n"
        "    return v0\n\n"
        "    :gramforge_hide\n"
        "    const/4 v0, 0x1\n"
        "    return v0\n"
        ".end method\n"
    )


def locate_row(root: Path) -> Path:
    search = subprocess.run(
        ["rg", "--no-ignore", "-l", "-F", MARKER, "--glob", "*.smali", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )
    if search.returncode not in (0, 1):
        raise PatchMismatch(f"comment renderer search failed: {search.stderr.strip()}")
    matches = [Path(line) for line in search.stdout.splitlines()]
    if len(matches) != 1:
        raise PatchMismatch(f"expected one Compose CommentRow, found {len(matches)}")
    return matches[0]


LEGACY_LIST_FILTER_SMALI = """.class public final Lcom/gramforge/CommentListFilter;
.super Ljava/lang/Object;

.method public static shouldHideRow(LX/062s;)Z
    .locals 3
    if-eqz p0, :keep
    iget-object v0, p0, LX/062s;->A08:LX/0405;
    sget-object v1, LX/0405;->A05:LX/0405;
    if-ne v0, v1, :original
    iget-object v0, p0, LX/062s;->A0U:Ljava/lang/String;
    if-nez v0, :check
    :original
    iget-object v0, p0, LX/062s;->A0P:Ljava/lang/String;
    :check
    if-eqz v0, :keep
    invoke-virtual {v0}, Ljava/lang/String;->isEmpty()Z
    move-result v1
    if-nez v1, :keep
    invoke-static {v0}, Lcom/gramforge/CommentFilter;->shouldHide(Ljava/lang/String;)Z
    move-result v2
    return v2
    :keep
    const/4 v2, 0x0
    return v2
.end method

.method public static filter(Ljava/util/List;)Ljava/util/List;
    .locals 6
    if-eqz p0, :original
    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V
    invoke-interface {p0}, Ljava/util/List;->iterator()Ljava/util/Iterator;
    move-result-object v1
    const/4 v2, 0x0
    :next
    invoke-interface {v1}, Ljava/util/Iterator;->hasNext()Z
    move-result v3
    if-eqz v3, :done
    invoke-interface {v1}, Ljava/util/Iterator;->next()Ljava/lang/Object;
    move-result-object v3
    instance-of v4, v3, LX/062s;
    if-eqz v4, :keep
    move-object v4, v3
    check-cast v4, LX/062s;
    invoke-static {v4}, Lcom/gramforge/CommentListFilter;->shouldHideRow(LX/062s;)Z
    move-result v4
    if-eqz v4, :keep
    add-int/lit8 v2, v2, 0x1
    goto :next
    :keep
    invoke-interface {v0, v3}, Ljava/util/List;->add(Ljava/lang/Object;)Z
    goto :next
    :done
    const-string v3, "GramForgeCommentFilter"
    invoke-static {v2}, Ljava/lang/String;->valueOf(I)Ljava/lang/String;
    move-result-object v4
    invoke-static {v3, v4}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
    if-eqz v2, :original
    return-object v0
    :original
    return-object p0
.end method
"""

MODEL_456_SIGNATURE = ".method public static final A06(LX/0408;LX/0407;LX/0407;LX/040O;LX/041v;LX/043r;LX/043s;LX/043u;LX/03U8;LX/0402;LX/042v;LX/03S5;LX/0OBj;LX/0mgq;ZZ)LX/0OBm;"
MODEL_456_ANCHOR = (
    "    iput-object v1, v2, LX/045q;->A0A:Ljava/util/List;\n\n"
    "    iput-object v9, v2, LX/045q;->A03:LX/0OBi;\n\n"
    "    move-object/from16 v1, v16\n\n"
    "    iput-object v1, v2, LX/045q;->A0B:Ljava/util/List;\n\n"
    "    iput-object v0, v2, LX/045q;->A02:LX/03U8;"
)
MODEL_456_HOOK = (
    "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n"
    "    move-result-object v1\n\n"
)


def patch_456(root: Path, *, check: bool = False) -> list[str]:
    """Filter Instagram 456's Compose CommentRow before entering composition."""
    files = list(root.glob("smali*/X/035r.smali"))
    if len(files) != 1:
        raise PatchMismatch("Instagram 456 comment-row owner changed")
    path = files[0]
    source = path.read_text()
    signature = (
        ".method public static final A00(LX/1Ghm;LX/06DP;LX/062s;"
        "LX/03U8;LX/0mry;LX/035o;IIZZZZZ)V"
    )
    methods = [
        match.group() for match in METHOD_RE.finditer(source)
        if match.group().splitlines()[0] == signature
    ]
    if len(methods) != 1:
        raise PatchMismatch("Instagram 456 Compose CommentRow signature changed")
    method = methods[0]
    anchor = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5, v9}, LX/014D;->A0b(Ljava/lang/Object;I)V\n\n"
        "    const/4 v15, 0x1"
    )
    field = "LX/062s;->A0P:Ljava/lang/String;"
    if (
        method.count(anchor) != 1
        or method.count("iget-object v7, v5, " + field) != 1
        or ".locals 55" not in method
        or "invoke-interface {v0, v1}, LX/1Ghm;->Hv8(I)V" not in method
        or "gramforge_comment_visible" in source
    ):
        raise PatchMismatch("Instagram 456 CommentRow model/body changed")
    helper = root / path.relative_to(root).parts[0] / "com/gramforge/CommentFilter.smali"
    if helper.is_file() or list(root.glob("smali*/com/gramforge/CommentFilter.smali")):
        raise PatchMismatch("Instagram 456 comment filter already applied")
    hook = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5, v9}, LX/014D;->A0b(Ljava/lang/Object;I)V\n\n"
        "    invoke-static {v5}, Lcom/gramforge/CommentListFilter;->shouldHideRow(LX/062s;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :gramforge_comment_visible\n\n"
        "    return-void\n\n"
        "    :gramforge_comment_visible\n\n"
        "    const/4 v15, 0x1"
    )
    # Both Compose and Litho consume this flattened presentation state.
    # The backing repository, non-comment rows and pagination remain untouched.
    model_files = list(root.glob("smali*/X/03S5.smali"))
    if len(model_files) != 1:
        raise PatchMismatch("456 comment presentation model moved")
    model_path = model_files[0]
    model_source = model_path.read_text()
    model_methods = [m.group() for m in METHOD_RE.finditer(model_source)
                     if m.group().splitlines()[0] == MODEL_456_SIGNATURE]
    if len(model_methods) != 1 or model_methods[0].count(MODEL_456_ANCHOR) != 1:
        raise PatchMismatch("456 comment presentation list changed")
    model_method = model_methods[0]
    list_helper = helper.with_name("CommentListFilter.smali")
    if list(root.glob("smali*/com/gramforge/CommentListFilter.smali")):
        raise PatchMismatch("456 comment list filter already applied")
    display_hooks = [
        ("062F", "    iget-object v0, v0, LX/045q;->A0A:Ljava/util/List;\n\n    move-object/from16 v52, v0",
         "    invoke-static {v0}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v0", "    move-object/from16 v52, v0"),
        ("052K", "    iget-object v4, v10, LX/045q;->A0A:Ljava/util/List;\n\n    invoke-static {v4}, LX/02dF;->A03(Ljava/lang/Iterable;)LX/02dH;",
         "    invoke-static {v4}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v4", "    invoke-static {v4}, LX/02dF;->A03(Ljava/lang/Iterable;)LX/02dH;"),
    ]
    display_updates = []
    for owner, anchor_text, injection, following in display_hooks:
        paths = list(root.glob(f"smali*/X/{owner}.smali"))
        if len(paths) != 1:
            raise PatchMismatch(f"456 comment display owner {owner} moved")
        display = paths[0]
        original = display.read_text()
        if original.count(anchor_text) != 1:
            raise PatchMismatch(f"456 comment display list {owner} changed")
        replacement = anchor_text.replace(following, injection + "\n\n" + following)
        display_updates.append((display, original.replace(anchor_text, replacement, 1)))
    if not check:
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text(runtime_smali())
        list_helper.write_text(LEGACY_LIST_FILTER_SMALI)
        for display, updated in display_updates:
            display.write_text(updated)
        path.write_text(source.replace(method, method.replace(anchor, hook, 1), 1))
        model_path.write_text(model_source.replace(model_method,
            model_method.replace(MODEL_456_ANCHOR, MODEL_456_HOOK + MODEL_456_ANCHOR, 1), 1))
    return ["spam templates", "generic reactions", "formulaic comments", "Litho presentation list"]



MODEL_457_SIGNATURE = ".method public static final A07(LX/0Cwz;LX/0Cwy;LX/0Cwy;LX/0Cxi;LX/0D3l;LX/0DBq;LX/0DBr;LX/0Cvj;LX/0Cwv;LX/0D7l;Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;LX/0Nxz;LX/0DBs;LX/0Gom;ZZZ)LX/0ejk;"
MODEL_457_ANCHOR = (
    "    iput-object v1, v2, LX/0DCZ;->A0C:Ljava/util/List;\n\n"
    "    iput-object v8, v2, LX/0DCZ;->A04:LX/0Nxy;\n\n"
    "    move-object/from16 v1, v16\n\n"
    "    iput-object v1, v2, LX/0DCZ;->A0D:Ljava/util/List;\n\n"
    "    iput-object v0, v2, LX/0DCZ;->A02:LX/0Cvj;"
)
MODEL_457_HOOK = MODEL_456_HOOK

MODEL_458_SIGNATURE = (
    ".method public static final A07(LX/0DBe;LX/0DBd;LX/0DBd;LX/0DBr;LX/0DE1;LX/0DHi;LX/0DHj;"
    "LX/0D1m;LX/0D9M;LX/0DFy;Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;"
    "LX/0QWm;LX/0DHy;LX/0FeG;ZZZ)LX/1Pie;"
)
MODEL_458_ANCHOR = (
    "    iput-object v0, v2, LX/0DMP;->A0C:Ljava/util/List;\n\n"
    "    iput-object v9, v2, LX/0DMP;->A04:LX/0QWl;\n\n"
    "    move-object/from16 v0, v16\n\n"
    "    iput-object v0, v2, LX/0DMP;->A0D:Ljava/util/List;\n\n"
    "    iput-object v1, v2, LX/0DMP;->A02:LX/0D1m;"
)
MODEL_458_HOOK = (
    "    invoke-static {v0}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n"
    "    move-result-object v0\n\n"
)


def patch_458(root: Path, *, check: bool = False) -> list[str]:
    """Filter Instagram 458's Compose CommentRow before entering composition."""
    files = list(root.glob("smali*/X/0DZ1.smali"))
    if len(files) != 1:
        raise PatchMismatch("Instagram 458 comment-row owner changed")
    path = files[0]
    source = path.read_text()
    signature = (
        ".method public static final A00(LX/1Pmk;LX/0IbF;LX/0Drx;"
        "LX/0D1m;LX/0lns;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;IIIZZZZZ)V"
    )
    methods = [
        match.group() for match in METHOD_RE.finditer(source)
        if match.group().splitlines()[0] == signature
    ]
    if len(methods) != 1:
        raise PatchMismatch("Instagram 458 Compose CommentRow signature changed")
    method = methods[0]
    anchor = (
        "    const v1, 0x29ce3e93\n\n"
        "    move-object/from16 v0, p0\n\n"
        "    invoke-interface {v0, v1}, LX/1Pmk;->HqO(I)V"
    )
    field = "LX/0Drx;->A0P:Ljava/lang/String;"
    if (
        method.count(anchor) != 1
        or method.count("iget-object v8, v3, " + field) != 1
        or ".locals 93" not in method
        or "gramforge_comment_visible" in source
    ):
        raise PatchMismatch("Instagram 458 CommentRow model/body changed")
    helper = root / path.relative_to(root).parts[0] / "com/gramforge/CommentFilter.smali"
    if helper.is_file() or list(root.glob("smali*/com/gramforge/CommentFilter.smali")):
        raise PatchMismatch("Instagram 458 comment filter already applied")
    hook = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5}, Lcom/gramforge/CommentListFilter;->shouldHideRow(LX/0Drx;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :gramforge_comment_visible\n\n"
        "    return-void\n\n"
        "    :gramforge_comment_visible\n\n"
        + anchor
    )
    model_files = list(root.glob("smali*/com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali"))
    if len(model_files) != 1:
        raise PatchMismatch("458 comment presentation model moved")
    model_path = model_files[0]
    model_source = model_path.read_text()
    model_methods = [m.group() for m in METHOD_RE.finditer(model_source)
                     if m.group().splitlines()[0] == MODEL_458_SIGNATURE]
    if len(model_methods) != 1 or model_methods[0].count(MODEL_458_ANCHOR) != 1:
        raise PatchMismatch("458 comment presentation list changed")
    model_method = model_methods[0]
    list_helper = helper.with_name("CommentListFilter.smali")
    if list(root.glob("smali*/com/gramforge/CommentListFilter.smali")):
        raise PatchMismatch("458 comment list filter already applied")
    display_hooks = [
        ("0Dwz", "    iget-object v1, v1, LX/0DMP;->A0C:Ljava/util/List;\n\n    move-object/from16 v84, v1",
         "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v1", "    move-object/from16 v84, v1"),
        ("0Di9", "    iget-object v1, v0, LX/0DMP;->A0C:Ljava/util/List;\n\n    invoke-static {v1}, LX/01fI;->A03(Ljava/lang/Iterable;)LX/01fK;",
         "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v1", "    invoke-static {v1}, LX/01fI;->A03(Ljava/lang/Iterable;)LX/01fK;"),
    ]
    display_updates = []
    for owner, anchor_text, injection, following in display_hooks:
        paths = list(root.glob(f"smali*/X/{owner}.smali"))
        if len(paths) != 1:
            raise PatchMismatch(f"458 comment display owner {owner} moved")
        display = paths[0]
        original = display.read_text()
        if original.count(anchor_text) != 1:
            raise PatchMismatch(f"458 comment display list {owner} changed")
        replacement = anchor_text.replace(following, injection + "\n\n" + following)
        display_updates.append((display, original.replace(anchor_text, replacement, 1)))
    if not check:
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text(runtime_smali())
        list_helper.write_text(LEGACY_LIST_FILTER_SMALI.replace("062s", "0Drx").replace("0405", "0DBb"))
        for display, updated in display_updates:
            display.write_text(updated)
        path.write_text(source.replace(method, method.replace(anchor, hook, 1), 1))
        model_path.write_text(model_source.replace(model_method,
            model_method.replace(MODEL_458_ANCHOR, MODEL_458_HOOK + MODEL_458_ANCHOR, 1), 1))
    return ["spam templates", "generic reactions", "formulaic comments", "Litho presentation list"]


def patch_457(root: Path, *, check: bool = False) -> list[str]:
    """Filter Instagram 457's Compose CommentRow before entering composition."""
    files = list(root.glob("smali*/X/0ENO.smali"))
    if len(files) != 1:
        raise PatchMismatch("Instagram 457 comment-row owner changed")
    path = files[0]
    source = path.read_text()
    signature = (
        ".method public static final A00(LX/1ANm;LX/031k;LX/0DfA;"
        "LX/0Cvj;LX/0eyn;LX/0Dtj;IIZZZZZ)V"
    )
    methods = [
        match.group() for match in METHOD_RE.finditer(source)
        if match.group().splitlines()[0] == signature
    ]
    if len(methods) != 1:
        raise PatchMismatch("Instagram 457 Compose CommentRow signature changed")
    method = methods[0]
    anchor = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5, v11}, LX/01Gs;->A0Y(Ljava/lang/Object;I)V\n\n"
        "    const/4 v14, 0x1"
    )
    field = "LX/0DfA;->A0P:Ljava/lang/String;"
    if (
        method.count(anchor) != 1
        or method.count("iget-object v7, v5, " + field) != 1
        or ".locals 57" not in method
        or "invoke-interface {v0, v1}, LX/1ANm;->Hql(I)V" not in method
        or "gramforge_comment_visible" in source
    ):
        raise PatchMismatch("Instagram 457 CommentRow model/body changed")
    helper = root / path.relative_to(root).parts[0] / "com/gramforge/CommentFilter.smali"
    if helper.is_file() or list(root.glob("smali*/com/gramforge/CommentFilter.smali")):
        raise PatchMismatch("Instagram 457 comment filter already applied")
    hook = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5, v11}, LX/01Gs;->A0Y(Ljava/lang/Object;I)V\n\n"
        "    invoke-static {v5}, Lcom/gramforge/CommentListFilter;->shouldHideRow(LX/0DfA;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :gramforge_comment_visible\n\n"
        "    return-void\n\n"
        "    :gramforge_comment_visible\n\n"
        "    const/4 v14, 0x1"
    )
    # Both Compose and Litho consume this flattened presentation state.
    # The backing repository, non-comment rows and pagination remain untouched.
    model_files = list(root.glob("smali*/com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali"))
    if len(model_files) != 1:
        raise PatchMismatch("457 comment presentation model moved")
    model_path = model_files[0]
    model_source = model_path.read_text()
    model_methods = [m.group() for m in METHOD_RE.finditer(model_source)
                     if m.group().splitlines()[0] == MODEL_457_SIGNATURE]
    if len(model_methods) != 1 or model_methods[0].count(MODEL_457_ANCHOR) != 1:
        raise PatchMismatch("457 comment presentation list changed")
    model_method = model_methods[0]
    list_helper = helper.with_name("CommentListFilter.smali")
    if list(root.glob("smali*/com/gramforge/CommentListFilter.smali")):
        raise PatchMismatch("457 comment list filter already applied")
    display_hooks = [
        ("0DeA", "    iget-object v1, v1, LX/0DCZ;->A0C:Ljava/util/List;\n\n    move-object/from16 v84, v1",
         "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v1", "    move-object/from16 v84, v1"),
        ("0Dfg", "    iget-object v1, v0, LX/0DCZ;->A0C:Ljava/util/List;\n\n    invoke-static {v1}, LX/02gF;->A03(Ljava/lang/Iterable;)LX/02gK;",
         "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v1", "    invoke-static {v1}, LX/02gF;->A03(Ljava/lang/Iterable;)LX/02gK;"),
    ]
    display_updates = []
    for owner, anchor_text, injection, following in display_hooks:
        paths = list(root.glob(f"smali*/X/{owner}.smali"))
        if len(paths) != 1:
            raise PatchMismatch(f"457 comment display owner {owner} moved")
        display = paths[0]
        original = display.read_text()
        if original.count(anchor_text) != 1:
            raise PatchMismatch(f"457 comment display list {owner} changed")
        replacement = anchor_text.replace(following, injection + "\n\n" + following)
        display_updates.append((display, original.replace(anchor_text, replacement, 1)))
    if not check:
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text(runtime_smali())
        list_helper.write_text(LEGACY_LIST_FILTER_SMALI.replace("062s", "0DfA").replace("0405", "0Cwx"))
        for display, updated in display_updates:
            display.write_text(updated)
        path.write_text(source.replace(method, method.replace(anchor, hook, 1), 1))
        model_path.write_text(model_source.replace(model_method,
            model_method.replace(MODEL_457_ANCHOR, MODEL_457_HOOK + MODEL_457_ANCHOR, 1), 1))
    return ["spam templates", "generic reactions", "formulaic comments", "Litho presentation list"]


MODEL_459_SIGNATURE = (
    ".method public static final A07(LX/0DBr;LX/0DBp;LX/0DBp;LX/0DBt;LX/0DFy;LX/0DIy;LX/0DJ1;"
    "LX/0D4N;LX/0DBe;LX/0DHP;Lcom/instagram/comments/mvvm/viewmodel/CommentListViewModel;"
    "LX/0QNc;LX/0DJL;LX/0QNf;LX/0QgY;ZZZ)LX/1Oiu;"
)
MODEL_459_ANCHOR = (
    "    iput-object v1, v10, LX/0DN0;->A0C:Ljava/util/List;\n\n"
    "    iput-object v9, v10, LX/0DN0;->A04:LX/0QNb;\n\n"
    "    move-object/from16 v1, v16\n\n"
    "    iput-object v1, v10, LX/0DN0;->A0D:Ljava/util/List;\n\n"
    "    iput-object v0, v10, LX/0DN0;->A02:LX/0D4N;"
)
MODEL_459_HOOK = (
    "    invoke-static {v1}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n"
    "    move-result-object v1\n\n"
)
# 459 keeps the translation state as a boxed Integer (A0M) compared by identity
# with the shared pool's SHOW_TRANSLATION (0008.A0C); A0V is the translation and
# A0Q the comment as written.
LIST_FILTER_459_SMALI = LEGACY_LIST_FILTER_SMALI.replace(
    """    iget-object v0, p0, LX/062s;->A08:LX/0405;
    sget-object v1, LX/0405;->A05:LX/0405;
    if-ne v0, v1, :original
    iget-object v0, p0, LX/062s;->A0U:Ljava/lang/String;
    if-nez v0, :check
    :original
    iget-object v0, p0, LX/062s;->A0P:Ljava/lang/String;""",
    """    iget-object v0, p0, LX/0Dnr;->A0M:Ljava/lang/Integer;
    sget-object v1, LX/0008;->A0C:Ljava/lang/Integer;
    if-ne v0, v1, :original
    iget-object v0, p0, LX/0Dnr;->A0V:Ljava/lang/String;
    if-nez v0, :check
    :original
    iget-object v0, p0, LX/0Dnr;->A0Q:Ljava/lang/String;""",
).replace("062s", "0Dnr")
COMMENT_ROW_459_SIGNATURE = (
    ".method public static final A01(LX/1Olg;LX/070k;LX/0Dnr;"
    "LX/0D4N;LX/0mxq;Lkotlin/jvm/functions/Function0;Lkotlin/jvm/functions/Function0;IIIZZZZZ)V"
)
COMMENT_ROW_459_ANCHOR = (
    "    const v0, 0x29ce3e93\n\n"
    "    move-object/from16 v1, p0\n\n"
    "    invoke-interface {v1, v0}, LX/1Olg;->Hkg(I)V"
)
FILTER_CALL = "    invoke-static {v0}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;\n\n    move-result-object v0"
DISPLAY_459_HOOKS = [
    ("0ELO", "    iget-object v0, v5, LX/0DN0;->A0C:Ljava/util/List;\n\n    move-object/from16 v79, v0",
     FILTER_CALL, "    move-object/from16 v79, v0"),
    ("0De4", "    iget-object v0, v10, LX/0DN0;->A0C:Ljava/util/List;\n\n    invoke-static {v0}, LX/03zR;->A03(Ljava/lang/Iterable;)LX/03zW;",
     FILTER_CALL, "    invoke-static {v0}, LX/03zR;->A03(Ljava/lang/Iterable;)LX/03zW;"),
]


def patch_459(root: Path, *, check: bool = False) -> list[str]:
    """Filter Instagram 459's Compose CommentRow before entering composition."""
    files = list(root.glob("smali*/X/0Cqi.smali"))
    if len(files) != 1:
        raise PatchMismatch("Instagram 459 comment-row owner changed")
    path = files[0]
    source = path.read_text()
    methods = [
        match.group() for match in METHOD_RE.finditer(source)
        if match.group().splitlines()[0] == COMMENT_ROW_459_SIGNATURE
    ]
    if len(methods) != 1:
        raise PatchMismatch("Instagram 459 Compose CommentRow signature changed")
    method = methods[0]
    anchor = COMMENT_ROW_459_ANCHOR
    if (
        method.count(anchor) != 1
        or method.count("iget-object v0, v2, LX/0Dnr;->A0V:Ljava/lang/String;") != 1
        or method.count("iget-object v0, v2, LX/0Dnr;->A0Q:Ljava/lang/String;") != 1
        or method.count("sget-object v38, LX/0008;->A0C:Ljava/lang/Integer;") != 1
        or ".locals 94" not in method
        or "gramforge_comment_visible" in source
    ):
        raise PatchMismatch("Instagram 459 CommentRow model/body changed")
    helper = root / path.relative_to(root).parts[0] / "com/gramforge/CommentFilter.smali"
    if helper.is_file() or list(root.glob("smali*/com/gramforge/CommentFilter.smali")):
        raise PatchMismatch("Instagram 459 comment filter already applied")
    hook = (
        "    move-object/from16 v5, p2\n\n"
        "    invoke-static {v5}, Lcom/gramforge/CommentListFilter;->shouldHideRow(LX/0Dnr;)Z\n\n"
        "    move-result v0\n\n"
        "    if-eqz v0, :gramforge_comment_visible\n\n"
        "    return-void\n\n"
        "    :gramforge_comment_visible\n\n"
        + anchor
    )
    model_files = list(root.glob("smali*/com/instagram/comments/mvvm/viewmodel/CommentListViewModel.smali"))
    if len(model_files) != 1:
        raise PatchMismatch("459 comment presentation model moved")
    model_path = model_files[0]
    model_source = model_path.read_text()
    model_methods = [m.group() for m in METHOD_RE.finditer(model_source)
                     if m.group().splitlines()[0] == MODEL_459_SIGNATURE]
    if len(model_methods) != 1 or model_methods[0].count(MODEL_459_ANCHOR) != 1:
        raise PatchMismatch("459 comment presentation list changed")
    model_method = model_methods[0]
    list_helper = helper.with_name("CommentListFilter.smali")
    if list(root.glob("smali*/com/gramforge/CommentListFilter.smali")):
        raise PatchMismatch("459 comment list filter already applied")
    display_updates = []
    for owner, anchor_text, injection, following in DISPLAY_459_HOOKS:
        paths = list(root.glob(f"smali*/X/{owner}.smali"))
        if len(paths) != 1:
            raise PatchMismatch(f"459 comment display owner {owner} moved")
        display = paths[0]
        original = display.read_text()
        if original.count(anchor_text) != 1:
            raise PatchMismatch(f"459 comment display list {owner} changed")
        replacement = anchor_text.replace(following, injection + "\n\n" + following)
        display_updates.append((display, original.replace(anchor_text, replacement, 1)))
    if not check:
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text(runtime_smali())
        list_helper.write_text(LIST_FILTER_459_SMALI)
        for display, updated in display_updates:
            display.write_text(updated)
        path.write_text(source.replace(method, method.replace(anchor, hook, 1), 1))
        model_path.write_text(model_source.replace(model_method,
            model_method.replace(MODEL_459_ANCHOR, MODEL_459_HOOK + MODEL_459_ANCHOR, 1), 1))
    return ["spam templates", "generic reactions", "formulaic comments", "Litho presentation list"]


def patch(root: Path, *, check: bool = False) -> list[str]:
    if not root.is_dir():
        raise PatchMismatch(f"decoded APK directory not found: {root}")
    candidates = list(root.glob("smali*/X/0Cqi.smali"))
    if len(candidates) == 1 and "0x29ce3e93" in candidates[0].read_text():
        return patch_459(root, check=check)
    candidates = list(root.glob("smali*/X/0DZ1.smali"))
    if len(candidates) == 1 and "0x29ce3e93" in candidates[0].read_text():
        return patch_458(root, check=check)
    candidates = list(root.glob("smali*/X/0ENO.smali"))
    if len(candidates) == 1 and "0x2a42899e" in candidates[0].read_text():
        return patch_457(root, check=check)
    if list(root.glob("smali*/X/035r.smali")):
        return patch_456(root, check=check)
    path = locate_row(root)
    source = path.read_text()
    matches = [match for match in METHOD_RE.finditer(source) if MARKER in match.group()]
    if len(matches) != 1:
        raise PatchMismatch(f"expected one Compose CommentRow method, found {len(matches)}")
    method = matches[0].group()
    profiles = [profile for profile in PROFILES if method.startswith(profile[0] + "\n")]
    if len(profiles) != 1:
        raise PatchMismatch("CommentRow signature changed")
    _, model_field, anchor, compose_call = profiles[0]
    if "gramforge_comment_visible" in source:
        raise PatchMismatch("comment filter already applied")
    if (
        ".locals 59" not in method
        or method.count(anchor) != 1
        or method.count(model_field) != 1
        or compose_call not in method
    ):
        raise PatchMismatch("CommentRow body or model text field changed")
    helper = root / path.relative_to(root).parts[0] / "com/gramforge/CommentFilter.smali"
    if helper.exists() or any(root.glob("smali*/com/gramforge/CommentFilter.smali")):
        raise PatchMismatch("comment filter helper already exists")
    hook = HOOK.replace(MODEL_FIELD, model_field)
    updated = method.replace(
        anchor, anchor.replace("    const/4 v14, 0x1", hook + "    const/4 v14, 0x1"), 1
    )
    if not check:
        helper.parent.mkdir(parents=True, exist_ok=True)
        helper.write_text(runtime_smali())
        path.write_text(source.replace(method, updated, 1))
    return ["spam templates", "generic reactions", "formulaic comments"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without modifying smali")
    args = parser.parse_args()
    try:
        labels = patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Instagram comment filter incompatible: {exc}\n")
    print("GramForge comment filter " + ("verified" if args.check else "patched") + ": " + ", ".join(labels))


if __name__ == "__main__":
    main()
