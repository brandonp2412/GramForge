# HushGram QA

Production and isolated QA builds share `build-instagram.sh`, with different package identities and signing keys. Keep stock APKs, signing keys, credentials, device identifiers and logs outside Git.

Run `./check-instagram-update.sh` to stage verified releases. With an existing verified stock XAPK, use `GRAMFORGE_BUILD_MODE=qa ./build-instagram.sh <stock.xapk> <external-output-directory>`. Then `./qa/android/build.sh <external-output-directory>` builds an instrumentation APK signed by the QA key. Install both QA APKs on your own test device; execute `adb shell am instrument -w nz.presley.gramforge.fixtureqa/.FilterFixtures`.

The fixtures cover native recommendation models, author-comment filtering, original/translated comment bodies, notification prompt gates, sponsored/organic content, navigation defaults, and local notification delivery when Android permits notifications. They do not prove remote push delivery or every live advertising surface. Test live authentication, playback, shared Reels, comments, and navigation before promotion. Production never uses the QA package or QA key.
