#!/usr/bin/env python3
"""Hide formulaic Instagram comments, including spam, bait and stock reactions.

The on-device matcher keeps no personal data and makes no network calls.
Comments are dropped wherever the comment sheet stores its display list, which
covers replies and both of Instagram's renderers, and again where a row draws.

CommentListViewModel$rowModels$1 keeps its real name, so it is the way in: it
names the list state, the list field and the comment row model.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path

from smali_match import (
    GAP,
    MOVES,
    OBJ,
    REG,
    Edits,
    PatchMismatch,
    header,
    helper_path,
    methods,
    one,
    require_public,
    require_public_field,
    search,
)

ROW_MODELS = "com/instagram/comments/mvvm/viewmodel/CommentListViewModel$rowModels$1.smali"
RUNTIME_CLASS = "Lcom/gramforge/CommentFilter;"
LIST_CLASS = "Lcom/gramforge/CommentListFilter;"
LIST = "Ljava/util/List;"
STRING = "Ljava/lang/String;"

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


LIST_SMALI = """.class public final Lcom/gramforge/CommentListFilter;
.super Ljava/lang/Object;

.method public static shouldHideRow({row})Z
    .locals 2
    if-eqz p0, :keep
    iget-object v0, p0, {row}->{state_field}:{state_type}
    sget-object v1, {shown_owner}->{shown_name}:{state_type}
    if-ne v0, v1, :original
    iget-object v0, p0, {row}->{translation}:Ljava/lang/String;
    if-nez v0, :check
    :original
    iget-object v0, p0, {row}->{text}:Ljava/lang/String;
    :check
    if-eqz v0, :keep
    invoke-virtual {{v0}}, Ljava/lang/String;->isEmpty()Z
    move-result v1
    if-nez v1, :keep
    invoke-static {{v0}}, Lcom/gramforge/CommentFilter;->shouldHide(Ljava/lang/String;)Z
    move-result v0
    return v0
    :keep
    const/4 v0, 0x0
    return v0
.end method

.method public static filter(Ljava/util/List;)Ljava/util/List;
    .locals 5
    if-eqz p0, :original
    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {{v0}}, Ljava/util/ArrayList;-><init>()V
    invoke-interface {{p0}}, Ljava/util/List;->iterator()Ljava/util/Iterator;
    move-result-object v1
    const/4 v2, 0x0
    :next
    invoke-interface {{v1}}, Ljava/util/Iterator;->hasNext()Z
    move-result v3
    if-eqz v3, :done
    invoke-interface {{v1}}, Ljava/util/Iterator;->next()Ljava/lang/Object;
    move-result-object v3
    instance-of v4, v3, {row}
    if-eqz v4, :keep
    move-object v4, v3
    check-cast v4, {row}
    invoke-static {{v4}}, Lcom/gramforge/CommentListFilter;->shouldHideRow({row})Z
    move-result v4
    if-eqz v4, :keep
    add-int/lit8 v2, v2, 0x1
    goto :next
    :keep
    invoke-interface {{v0, v3}}, Ljava/util/List;->add(Ljava/lang/Object;)Z
    goto :next
    :done
    if-eqz v2, :original
    const-string v3, "GramForgeCommentFilter"
    invoke-static {{v2}}, Ljava/lang/String;->valueOf(I)Ljava/lang/String;
    move-result-object v4
    invoke-static {{v3, v4}}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I
    return-object v0
    :original
    return-object p0
.end method

.method public static store(Ljava/util/List;{sheet})V
    .locals 1
    invoke-static {{p0}}, Lcom/gramforge/CommentListFilter;->filter(Ljava/util/List;)Ljava/util/List;
    move-result-object v0
    iput-object v0, p1, {sheet}->{rows}:Ljava/util/List;
    return-void
.end method
"""
ROW_HOOK = """
    # GramForge: skip formulaic comment rows before Compose opens a group.
    invoke-static/range {{p2 .. p2}}, Lcom/gramforge/CommentListFilter;->shouldHideRow({row})Z

    move-result v0

    if-eqz v0, :gramforge_comment_visible

    return-void

    :gramforge_comment_visible
"""


def list_model(root: Path) -> tuple[str, str, str]:
    """(sheet state class, display list field, comment row class)."""
    source = one((p for d in root.glob("smali*") if (p := d / ROW_MODELS).is_file()),
                 "CommentListViewModel$rowModels$1").read_text()
    kinds = list(dict.fromkeys(re.findall(rf"instance-of {REG}, {REG}, ({OBJ})", source)))
    stores = re.findall(rf"iput-object {REG}, {REG}, ({OBJ})->(\w+):{re.escape(LIST)}", source)
    reads = re.findall(rf"iget-object {REG}, {REG}, ({OBJ})->(\w+):{re.escape(LIST)}", source)
    if not stores or not reads or reads[0] != stores[0] or len({owner for owner, _ in stores}) != 1:
        raise PatchMismatch("comment display list changed")
    sheet, rows = reads[0]
    return sheet, rows, one((k for k in kinds if k != sheet), "comment row model")


def shown_text(files: dict[Path, str], row: str) -> dict[str, str]:
    """Fields holding a comment's text and its translation, from the code choosing between them."""
    r = re.escape(row)
    choice = re.compile(
        rf"iget-object {REG}, {REG}, {r}->(?P<state_field>\w+):(?P<state_type>{OBJ}){GAP}{MOVES}"
        rf"sget-object {REG}, (?P<shown_owner>{OBJ})->(?P<shown_name>\w+):(?P=state_type){GAP}{MOVES}"
        rf"if-ne {REG}, {REG}, :(?P<original>\w+){GAP}"
        rf"iget-object {REG}, {REG}, {r}->(?P<translation>\w+):{re.escape(STRING)}")
    found = set()
    for source in files.values():
        for method in methods(source):
            for match in choice.finditer(method):
                text = re.search(rf"(?m)^\s*:{match['original']}{GAP}"
                                 rf"iget-object {REG}, {REG}, {r}->(\w+):{re.escape(STRING)}", method)
                if text:
                    parts = match.groupdict() | {"text": text.group(1)}
                    del parts["original"]
                    found.add(tuple(sorted(parts.items())))
    fields = dict(one(found, "choice between comment text and translation"))
    if fields["text"] == fields["translation"]:
        raise PatchMismatch("comment text and translation are the same field")
    return fields


def patch(root: Path, *, check: bool = False) -> list[str]:
    sheet, rows, row = list_model(root)
    files = {path: path.read_text() for path in search(root, row)}
    text = shown_text(files, row)

    # The row composable: (composer, modifier, comment, ..., five flags).
    composable = re.compile(rf"\.method public static final \w+\({OBJ}{OBJ}{re.escape(row)}[^)\n]*IZZZZZ\)V$")
    row_path, row_method = one(
        ((path, m) for path, source in files.items() for m in methods(source) if composable.match(header(m))),
        "Compose comment row")
    helper = helper_path(root, row_path, "CommentFilter.smali")
    list_helper = helper_path(root, row_path, "CommentListFilter.smali")
    first = re.search(r"(?m)^    \.locals (\d+)\n", row_method)
    if first is None or int(first.group(1)) < 1:
        raise PatchMismatch("Compose comment row has no scratch register")
    # Keep parameter annotations and .prologue where they are: insert before the first instruction.
    start = re.compile(r"(?m)^    [a-z]").search(row_method, first.end())

    store = re.compile(rf"(?m)^    iput-object ({REG}), ({REG}), {re.escape(f'{sheet}->{rows}:{LIST}')}$")
    writers = {path: found for path in search(root, f"{sheet}->{rows}:{LIST}")
               if (found := len(store.findall(path.read_text())))}
    if not any(path.name == "CommentListViewModel$rowModels$1.smali" for path in writers) or len(writers) < 2:
        raise PatchMismatch("comment display list is stored somewhere new")

    require_public(root, sheet, row, text["state_type"], text["shown_owner"])
    require_public_field(root, sheet, rows, LIST)
    for field, kind in ((text["state_field"], text["state_type"]), (text["text"], STRING),
                        (text["translation"], STRING)):
        require_public_field(root, row, field, kind)

    edits = Edits()
    edits.replace(row_path, row_method, row_method[:start.start()].rstrip("\n") + "\n"
                  + ROW_HOOK.format(row=row) + "\n" + row_method[start.start():], "comment row")
    for path in writers:
        edits.write(path, store.sub(
            lambda m: f"    invoke-static {{{m[1]}, {m[2]}}}, {LIST_CLASS}->store({LIST}{sheet})V", edits.read(path)))
    edits.write(helper, runtime_smali())
    edits.write(list_helper, LIST_SMALI.format(sheet=sheet, rows=rows, row=row, **text))
    if not check:
        edits.commit()
    return ["spam templates", "generic reactions", "formulaic comments"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded_apk", type=Path)
    parser.add_argument("--check", action="store_true", help="validate without modifying smali")
    args = parser.parse_args()
    try:
        labels = patch(args.decoded_apk, check=args.check)
    except PatchMismatch as exc:
        parser.exit(1, f"ERROR: Comment filter patch incompatible with this Instagram build: {exc}\n")
    print(f"GramForge comment filter {'verified' if args.check else 'patched'}: {', '.join(labels)}")


if __name__ == "__main__":
    main()
