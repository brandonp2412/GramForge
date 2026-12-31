#!/usr/bin/env python3
"""Set GramForge's defaults in the pinned HushGram extension, failing closed."""
import argparse
import re
from pathlib import Path

BOOL = "Ljava/lang/Boolean;"
SETTING = "Lapp/hushgram/extension/shared/settings/BooleanSetting;"
DEFAULTS = {
    "hushgram_hide_ads": True,
    "hushgram_hide_paid_partnership_reels": True,
    "hushgram_hide_suggested_accounts": True,
    # Do not suppress ordinary recommended posts or shared reels.
    "hushgram_hide_suggested_posts": False,
    "hushgram_hide_threads_posts": False,
    "hushgram_hide_profile_suggestions": True,
    "hushgram_hide_follow_list_suggestions": True,
    "hushgram_hide_reels_suggestions": True,
    # Instagram's full-page "Catch up with friends" stories carousel between reels.
    "hushgram_hide_reels_stories": True,
    "hushgram_hide_inbox_suggestions": True,
    "hushgram_hide_instants": True,
    "hushgram_hide_new_message_suggestions": True,
    "hushgram_open_reel_links_first": True,
}
# Channel IDs observed on Samsung for non-Direct notifications. Unknown
# channels are deliberately left alone until classified; ig_direct may carry
# more than text, so this is not proof of text-only notification delivery.
MUTED_CHANNELS = (
    "ig_product_announcements", "ig_friends_on_instagram", "ig_heads_up_comments",
    "ig_likes", "ig_other", "ig_heads_up_reminders_with_vibrations", "ig_photos_of_you",
    "ig_private_user_follow_request", "ig_mentions_in_bio", "ig_connections",
    "ig_alerts", "ig_direct_requests", "ig_new_followers",
    "ig_likes_and_comments_on_photos_of_you", "ig_support_requests",
    "ig_first_posts_and_stories", "ig_comment_likes", "ig_live_videos",
    "ig_highlights", "ig_shopping_drops", "ig_view_counts", "ig_direct_video_chat",
)
DEBUG_KEY = "morphe_debug"
WRITES = r'(?m)^\s+(?:move(?:-result)?(?:-object)?(?:/\S+)?|const(?:-\S+)?|sget(?:-\S+)?|iget(?:-\S+)?|new-instance|new-array|aget(?:-\S+)?)\s+'
NAV = {"home": "home", "reels": "reels", "direct": "messages", "search": "search", "profile": "profile", "create": "create"}

def rewrite(source: str, defaults: dict[str, bool], start_tab: str = "HOME", muted_channels: tuple[str, ...] = ()) -> str:
    pattern = r"(?ms)^\.method static constructor <clinit>\(\)V.*?^\.end method"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("Expected exactly one Settings initializer")
    match = matches[0]
    body = match.group()
    for key, enabled in defaults.items():
        pattern = (r'(?m)^(    const-string(?:/jumbo)? (v\d+), "' + re.escape(key)
                   + r'"\n\s*(?:const/4 v\d+, 0x[01]\n\s*)?invoke-direct \{(v\d+), \2, )(v\d+)([^\n]*\}, '
                   + re.escape(SETTING) + r'-><init>\(Ljava/lang/String;Ljava/lang/Boolean;[^\n]*\n)')
        hits = list(re.finditer(pattern, body))
        if len(hits) != 1:
            raise ValueError(f"Unexpected constructor for {key}: {len(hits)} matches")
        hit = hits[0]
        # Use the existing canonical boxed Boolean registers; ensure their definitions
        # precede the constructor and no other instruction writes them afterward.
        reg = "v4" if enabled else "v1"
        assignment = f"sget-object {reg}, Ljava/lang/Boolean;->{'TRUE' if enabled else 'FALSE'}:Ljava/lang/Boolean;"
        prefix = body[:hit.start()]
        pos = prefix.rfind(assignment)
        if pos < 0 or re.search(r'(?m)^\s+(?:move(?:-result)?(?:-object)?(?:/\S+)?|const(?:-\S+)?|sget(?:-\S+)?|iget(?:-\S+)?|new-instance|new-array|aget(?:-\S+)?)\s+' + reg + r'(?:,|$)', prefix[pos+len(assignment):]):
            raise ValueError(f"Boolean register not stable for {key}")
        body = body[:hit.start(4)] + reg + body[hit.end(4):]
    if muted_channels:
        if len(set(muted_channels)) != len(muted_channels) or any(not re.fullmatch(r"[A-Za-z0-9_]{1,128}", ch) or ch == "ig_direct" for ch in muted_channels):
            raise ValueError("Invalid muted notification channels")
        string_pattern = (
            r'(?m)^(    const-string(?:/jumbo)? (v\d+), "hushgram_muted_notification_channels"\n\s*)'
            r'(invoke-direct \{v\d+, \2, (v\d+)\}, Lapp/hushgram/extension/shared/settings/StringSetting;-><init>\(Ljava/lang/String;Ljava/lang/String;\)V\n)'
        )
        hits = list(re.finditer(string_pattern, body))
        if len(hits) != 1:
            raise ValueError("Unexpected muted notification channels constructor")
        hit = hits[0]
        reg = hit[4]
        assignment = f'const-string {reg}, ""'
        prefix = body[:hit.start()]
        pos = prefix.rfind(assignment)
        if pos < 0 or re.search(r'(?m)^\s+(?:move(?:-result)?(?:-object)?(?:/\S+)?|const(?:-\S+)?|sget(?:-\S+)?|iget(?:-\S+)?|new-instance|new-array|aget(?:-\S+)?)\s+' + reg + r'(?:,|$)', prefix[pos+len(assignment):]):
            raise ValueError("Empty string register not stable for muted notification channels")
        replacement = hit[1] + f'const-string {reg}, "{",".join(muted_channels)}"\n\n    ' + hit[3] + f'\n    const-string {reg}, ""\n'
        body = body[:hit.start()] + replacement + body[hit.end():]
    if start_tab not in {"HOME", "MESSAGES", "REELS", "SEARCH", "PROFILE"}:
        raise ValueError("Invalid start tab")
    enum = r'(?m)^(    const-string v\d+, "hushgram_start_tab"\n\s*sget-object v\d+, Lapp/hushgram/extension/instagram/reels/StartTab;->)(HOME|MESSAGES|REELS|SEARCH|PROFILE)(:Lapp/hushgram/extension/instagram/reels/StartTab;\n)'
    body, count = re.subn(enum, lambda m: m[1] + start_tab + m[3], body)
    if count != 1:
        raise ValueError("Start tab initializer changed")
    return source[:match.start()] + body + source[match.end():]

def set_debug_logging(source: str, enabled: bool) -> str:
    """Set the shared Debug logging default. Off unless a build opts in."""
    pattern = r"(?ms)^\.method static constructor <clinit>\(\)V.*?^\.end method"
    matches = list(re.finditer(pattern, source))
    if len(matches) != 1:
        raise ValueError("Expected exactly one BaseSettings initializer")
    match = matches[0]
    body = match.group()
    ctor = (r'(?m)^    const-string (v\d+), "' + DEBUG_KEY + r'"\n\s*'
            r'(    invoke-direct \{v\d+, \1, (v\d+)\}, ' + re.escape(SETTING)
            + r'-><init>\(Ljava/lang/String;Ljava/lang/Boolean;\)V\n)')
    hits = list(re.finditer(ctor, body))
    if len(hits) != 1:
        raise ValueError(f"Unexpected constructor for {DEBUG_KEY}: {len(hits)} matches")
    hit = hits[0]
    reg = hit[3]
    stock = f"sget-object {reg}, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;"
    prefix = body[:hit.start()]
    pos = prefix.rfind(stock)
    if pos < 0 or re.search(WRITES + reg + r'(?:,|$)', prefix[pos + len(stock):]):
        raise ValueError(f"Expected {DEBUG_KEY} to default to FALSE")
    if not enabled:
        return source
    # Box TRUE for this one constructor, then put FALSE back for later readers.
    on = f"sget-object {reg}, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;"
    body = body[:hit.start(2)] + f"    {on}\n\n" + hit[2] + f"\n    {stock}\n" + body[hit.end(2):]
    return source[:match.start()] + body + source[match.end():]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decoded", type=Path)
    for key in NAV:
        parser.add_argument("--hide-" + key, choices=["true", "false"], default="true" if key == "home" else "false")
    parser.add_argument("--debug-logging", choices=["true", "false"], default="false")
    args = parser.parse_args()
    defaults = DEFAULTS | {f"hushgram_hide_{value}_tab": getattr(args, "hide_" + key) == "true" for key, value in NAV.items()}
    start_tab = "HOME"
    if args.hide_home == "true":
        for key, value in (("direct", "MESSAGES"), ("reels", "REELS"), ("search", "SEARCH"), ("profile", "PROFILE")):
            if getattr(args, "hide_" + key) == "false":
                start_tab = value
                break
        else:
            raise SystemExit("Hiding Home requires another visible start tab")
    defaults["hushgram_show_messages_tab"] = start_tab == "MESSAGES"
    paths = list(args.decoded.glob("smali*/app/hushgram/extension/instagram/settings/Settings.smali"))
    if len(paths) != 1:
        raise SystemExit("Expected exactly one HushGram Settings class")
    path = paths[0]
    path.write_text(rewrite(path.read_text(), defaults, start_tab, MUTED_CHANNELS))
    base = list(args.decoded.glob("smali*/app/hushgram/extension/shared/settings/BaseSettings.smali"))
    if len(base) != 1:
        raise SystemExit("Expected exactly one HushGram BaseSettings class")
    base[0].write_text(set_debug_logging(base[0].read_text(), args.debug_logging == "true"))
    print(f"Debug logging default: {args.debug_logging}")
    print(f"Start tab: {start_tab}"); print("Verified HushGram defaults:", ", ".join(f"{k}={str(v).lower()}" for k, v in defaults.items()))

if __name__ == "__main__":
    main()
