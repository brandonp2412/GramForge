import runpy
from pathlib import Path

import pytest

MODULE = runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/patch-hushgram-defaults.py"))
rewrite = MODULE["rewrite"]

def fixture():
    return """
.method static constructor <clinit>()V
    .locals 8
    sget-object v1, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;
    sget-object v4, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;
    new-instance v2, Lapp/hushgram/extension/shared/settings/BooleanSetting;
    const-string v3, "hushgram_hide_home_tab"
    invoke-direct {v2, v3, v1, v7}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;Z)V
    new-instance v2, Lapp/hushgram/extension/shared/settings/BooleanSetting;
    const-string v3, "hushgram_hide_reels_tab"
    const/4 v7, 0x1
    invoke-direct {v2, v3, v1, v7}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;Z)V
    const-string v3, "hushgram_start_tab"
    sget-object v6, Lapp/hushgram/extension/instagram/reels/StartTab;->HOME:Lapp/hushgram/extension/instagram/reels/StartTab;
    return-void
.end method
"""

def test_home_and_start_defaults():
    result = rewrite(fixture(), {"hushgram_hide_home_tab": True, "hushgram_hide_reels_tab": False}, "MESSAGES")
    assert "invoke-direct {v2, v3, v4, v7}" in result
    assert "invoke-direct {v2, v3, v1, v7}" in result
    assert "StartTab;->MESSAGES:" in result

def test_missing_setting_fails_closed():
    with pytest.raises(ValueError):
        rewrite(fixture(), {"not_present": True})

def test_changed_register_fails_closed():
    changed = fixture().replace("new-instance v2", "const-string v4, \"bad\"\n    new-instance v2", 1)
    with pytest.raises(ValueError):
        rewrite(changed, {"hushgram_hide_home_tab": True})

def test_invalid_start_tab_fails_closed():
    with pytest.raises(ValueError):
        rewrite(fixture(), {}, "CREATE")


def notification_fixture():
    return fixture().replace("    return-void", """
    const-string v9, ""
    const-string v6, "hushgram_muted_notification_channels"

    invoke-direct {v2, v6, v9}, Lapp/hushgram/extension/shared/settings/StringSetting;-><init>(Ljava/lang/String;Ljava/lang/String;)V
    return-void""")

def test_notification_default_preserves_empty_register():
    result = rewrite(notification_fixture(), {}, "MESSAGES", ("ig_likes", "ig_direct_requests"))
    assert 'const-string v9, "ig_likes,ig_direct_requests"' in result
    assert result.count('const-string v9, ""') == 2

def test_never_mute_direct_channel():
    with pytest.raises(ValueError):
        rewrite(notification_fixture(), {}, "MESSAGES", ("ig_direct",))

def test_missing_muted_constructor_fails_closed():
    with pytest.raises(ValueError):
        rewrite(fixture(), {}, "MESSAGES", ("ig_likes",))


def test_instants_hidden_by_default():
    key = "hushgram_hide_instants"
    assert MODULE["DEFAULTS"][key] is True
    source = fixture().replace("hushgram_hide_home_tab", key)
    result = rewrite(source, {key: MODULE["DEFAULTS"][key]})
    assert f'const-string v3, "{key}"\n    invoke-direct {{v2, v3, v4, v7}}' in result


def test_reels_stories_page_hidden_by_default():
    key = "hushgram_hide_reels_stories"
    assert MODULE["DEFAULTS"][key] is True
    # HushGram 0.0.26 builds this setting with the two-argument constructor.
    source = fixture().replace(
        '    const-string v3, "hushgram_hide_home_tab"\n    invoke-direct {v2, v3, v1, v7}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;Z)V',
        f'    const-string v3, "{key}"\n\n    invoke-direct {{v2, v3, v1}}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;)V')
    assert key in source
    result = rewrite(source, {key: MODULE["DEFAULTS"][key]})
    assert f'const-string v3, "{key}"\n\n    invoke-direct {{v2, v3, v4}}' in result


set_debug_logging = MODULE["set_debug_logging"]

def base_fixture():
    return """
.method static constructor <clinit>()V
    .locals 20

    new-instance v0, Lapp/hushgram/extension/shared/settings/BooleanSetting;

    sget-object v3, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;

    const-string v1, "morphe_debug"

    invoke-direct {v0, v1, v3}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;)V

    sput-object v0, Lapp/hushgram/extension/shared/settings/BaseSettings;->DEBUG:Lapp/hushgram/extension/shared/settings/BooleanSetting;

    new-instance v10, Lapp/hushgram/extension/shared/settings/BooleanSetting;

    const-string v1, "morphe_debug_stacktrace"

    invoke-direct {v10, v1, v3, v2}, Lapp/hushgram/extension/shared/settings/BooleanSetting;-><init>(Ljava/lang/String;Ljava/lang/Boolean;Lapp/hushgram/extension/shared/settings/Setting$Availability;)V

    return-void
.end method
"""

def test_debug_logging_off_by_default_is_unchanged():
    assert set_debug_logging(base_fixture(), False) == base_fixture()

def test_debug_logging_on_restores_false_for_later_settings():
    result = set_debug_logging(base_fixture(), True)
    on = result.index("sget-object v3, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;")
    ctor = result.index("invoke-direct {v0, v1, v3}")
    off = result.index("sget-object v3, Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;", ctor)
    stack = result.index('"morphe_debug_stacktrace"')
    assert on < ctor < off < stack

def test_debug_logging_changed_default_fails_closed():
    changed = base_fixture().replace("->FALSE:", "->TRUE:", 1)
    with pytest.raises(ValueError):
        set_debug_logging(changed, False)

def test_debug_logging_missing_constructor_fails_closed():
    with pytest.raises(ValueError):
        set_debug_logging(base_fixture().replace('"morphe_debug"', '"morphe_other"'), True)
