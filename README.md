# GramForge

Builds signed, customized Instagram APKs from verified stock Instagram using [HushGram](https://github.com/SysAdminDoc/HushGram) and Morphe.

- Blocks ads and hides the Home tab.
- Suppresses suggested accounts in the feed, profile carousel and follow requests.
- Removes Reels Save/Repost buttons and their counts.
- Replaces organic Reels’ More button with immediate **Not interested** (sponsored Reels keep More).
- Hides Instants in the Direct inbox by default (reversible in HushGram settings > Messages).
- Suppresses notification prompts, hides the Message Requests link in Direct inbox navigation and the separate visible Requests header beside Messages, and customizes the launcher icon.
- Hides comments by a Reel’s author.
- Filters formulaic comments and replies (generic reactions, boilerplate praise, engagement bait and scams) on device. May hide genuine but unoriginal comments.

## Build

Requires Bash, Java, Python 3, `curl`, `jq`, `flock`, `unzip`, `rg`, Android SDK build-tools, and `APKEditor.jar` in the repository root.

```bash
mkdir -p ~/.config/gramforge
cp config.example.env ~/.config/gramforge/config.env
chmod 600 ~/.config/gramforge/config.env
./update-apps.sh
```

Set `GRAMFORGE_KEYSTORE` to a private keystore outside the repository and pin its existing certificate digest with `GRAMFORGE_EXPECTED_SIGNER_SHA256`. Stock Instagram is downloaded for you: the exact version and arm64 build named in HushGram's release receipt, accepted only if every split is signed by Meta (set `GRAMFORGE_STOCK_XAPK` to use your own copy, which gets the same checks). The updater also verifies the release receipt, patch bundle digests, and the exact applied patch report before signing. Configure navigation with the `HIDE_*` options. Release builds ship with HushGram's Debug logging off; set `GRAMFORGE_DEBUG_LOGGING=true` for a personal debugging build. Signed APKs are saved in `apk/`. Builds fail if upstream changes invalidate a patch.

## Automatic updates

`./cron-update.sh` can publish changed APKs (`APK_PUBLIC_DIR`, `APK_PUBLIC_URL`) and send Matrix notifications with source-linked changelogs (`MATRIX_*`).

For private ADB delivery, set `GRAMFORGE_ADB_SERIAL`, `GRAMFORGE_ADB_EXPECTED_MODEL`, and `GRAMFORGE_ADB_ONLY=true`. Installs preserve app data and retry if the device is unavailable or active; delivery requires a confirmed screen-off, asleep/dozing state.

If a download source is offline or does not have the new version yet, the updater keeps retrying quietly and sends one notification after three days (`GRAMFORGE_WAIT_ALERT_SECONDS`).

### New Instagram versions

Instagram renames its internals every release, so the patches in `tools/` look for what stays the same: resource names, preference strings, unobfuscated classes and the shape of the code. If a feature was rewritten and its patch can no longer identify it with certainty, the build stops and the installed app stays as it is.

To check the patches against real releases, decode some with Apktool and run:

```bash
GRAMFORGE_STOCK_CORPUS=/path/to/decoded-releases python3 -m pytest tests/test_stock_corpus.py
```

Keep keys, tokens, device identifiers, and host-specific settings in the local configuration—never in Git.

GramForge downloads [instagram-patches](https://github.com/brandonp2412/instagram-patches/releases/latest) separately from HushGram. HushGram supplies recommendations filtering and navigation; the custom bundle supplies notification prompt suppression and Reel author-comment filtering. Local patches preserve the remaining GramForge features. New Instagram versions are picked up without code changes (see below). GramForge selects a digest-verified stable Morphe desktop CLI by its embedded patcher version, not its desktop release tag (checking the ten most recent releases if latest differs).
