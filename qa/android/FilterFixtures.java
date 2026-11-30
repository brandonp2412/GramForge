package nz.presley.gramforge.fixtureqa;

import android.app.Instrumentation;
import android.app.Notification;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Bundle;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.util.Arrays;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.function.BooleanSupplier;
import java.util.function.ToIntFunction;

/**
 * Runs only against the separately signed GramForge QA package. The fixture
 * objects are synthetic; no Instagram credentials, sessions, or user data are read.
 */
public final class FilterFixtures extends Instrumentation {
    private static final String QA = "com.instagram.android.gramforgehushqa";
    private static final String IG = "app.hushgram.extension.instagram.";
    private static final String SHARED = "app.hushgram.extension.shared.";
    private final ArrayList<String> results = new ArrayList<>();
    private ClassLoader loader;
    private int failed;
    private boolean v457;
    private String nativeType(String oldType, String newType) { return v457 ? newType : oldType; }

    interface Check { void run() throws Exception; }

    @Override public void onCreate(Bundle args) { super.onCreate(args); start(); }

    @Override public void onStart() {
        Bundle result = new Bundle();
        try {
            Context target = getTargetContext();
            check(QA.equals(target.getPackageName()), "wrong target");
            loader = target.getClassLoader();
            v457 = target.getPackageManager().getPackageInfo(QA, 0).versionName.startsWith("457.");
            if (!Boolean.TRUE.equals(call(SHARED + "Utils", "settingsReady", new Class<?>[]{}))) {
                android.content.Intent launch = target.getPackageManager().getLaunchIntentForPackage(QA);
                check(launch != null, "QA launch intent missing");
                launch.addFlags(android.content.Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivitySync(launch);
                waitForIdleSync();
                for (int attempt = 0; attempt < 20 && !Boolean.TRUE.equals(call(SHARED + "Utils", "settingsReady", new Class<?>[]{})); attempt++)
                    android.os.SystemClock.sleep(250);
            }
            check(Boolean.TRUE.equals(call(SHARED + "Utils", "settingsReady", new Class<?>[]{})),
                  "HushGram settings not ready after normal launch");
            test("ad insertion + sponsored feed + organic control + comment ads", this::ads);
            test("Reels suggested account + organic control + switch off", this::reels);
            test("inbox Accounts to follow + ordinary inbox control + switch off", this::inbox);
            test("profile suggested row + switch off", this::profile);
            test("paid partnership + boosted + ordinary + shared Reel control", this::partnership);
            test("known non-DM notification channels + muted positive counter", this::notifications);
            test("formulaic comment filter + original-comment negative controls", this::comments);
            test("real comment models: original/translated text, controls and entire row removal", this::commentModels);
            test("author-comment filter core + null-media and non-author controls", this::author);
            test("Messages-first and Home-free navigation settings", this::navigation);
            test("native Instagram Reels suggestion model", this::nativeReels);
            test("notification opt-in gate methods", this::notificationPrompts);
            test("full Reel author adapter with native model objects", this::nativeAuthor);
            test("follow list and requests recommendation gates", this::followRequests);
            test("native ad injector rejects insertion before touching inputs", this::adInjector);
            if (getTargetContext().getSystemService(NotificationManager.class).areNotificationsEnabled())
                test("Android notification posting: Direct delivered, likes and requests suppressed", this::androidNotifications);
            else results.add("SKIP Android notification posting: QA app notification permission disabled");
            String counters = String.valueOf(call(SHARED + "diagnostics.FeedFilterCounters", "report", new Class<?>[]{}));
            String hooks = String.valueOf(call(SHARED + "diagnostics.HookStatus", "report", new Class<?>[]{}));
            result.putString("counters", counters);
            result.putString("hook_counters", hooks);
        } catch (Throwable t) {
            failed++;
            results.add("FAIL setup: " + root(t).getClass().getSimpleName() + ": " + root(t).getMessage());
        }
        result.putString("fixtures", String.join("\n", results));
        result.putInt("failed", failed);
        finish(failed == 0 ? -1 : 0, result);
    }

    private void test(String name, Check c) {
        try { c.run(); results.add("PASS " + name); }
        catch (Throwable t) {
            failed++;
            Throwable root = root(t);
            results.add("FAIL " + name + ": " + root.getClass().getSimpleName() + ": " + root.getMessage());
        }
    }

    private static Throwable root(Throwable t) {
        while (t.getCause() != null && t.getCause() != t) t = t.getCause();
        return t;
    }
    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }
    private Class<?> cls(String name) throws Exception { return Class.forName(name, true, loader); }
    private Object call(String type, String name, Class<?>[] args, Object... values) throws Exception {
        Method m = cls(type).getDeclaredMethod(name, args);
        m.setAccessible(true);
        return m.invoke(null, values);
    }
    private Object setting(String name) throws Exception {
        return cls(IG + "settings.Settings").getField(name).get(null);
    }
    private Object saved(Object s) throws Exception { return s.getClass().getMethod("savedValue").invoke(s); }
    private void save(Object s, Object value) throws Exception { s.getClass().getMethod("save", Object.class).invoke(s, value); }
    private void compare(String name, Check on, Check off) throws Exception {
        Object s = setting(name);
        Object original = saved(s);
        try { save(s, true); on.run(); save(s, false); off.run(); }
        finally { save(s, original); }
    }

    public enum Kind { MEDIA, ORGANIC, AD, INTENT_AWARE_AD_PIVOT, STAND_ALONE_MULTI_AD_PIVOT,
        SUGGESTED_USERS, CREATORS_YOU_MAY_FOLLOW, NETEGO_SUGGESTED_USERS, NETEGO_SUGGESTED_CREATORS }
    public static final class Item { public final Kind kind; Item(Kind k) { kind = k; } }
    public static final class Unit {
        private final String name;
        Unit(String n) { name = n; }
        public String getName() { return name; }
    }
    public static final class Clip {
        final Boolean paid;
        final String boost;
        Clip(Boolean p, String b) { paid = p; boost = b; }
    }

    private void ads() throws Exception {
        String type = IG + "ads.Ads";
        Object media = new Item(Kind.MEDIA);
        Object pivot = new Item(Kind.INTENT_AWARE_AD_PIVOT);
        ToIntFunction<Object> sponsored = item -> 1;
        ToIntFunction<Object> organic = item -> 0;
        Class<?>[] feedArgs = {Object.class, ToIntFunction.class};
        compare("HIDE_ADS", () -> {
            check(Boolean.TRUE.equals(call(type, "hide", new Class<?>[]{})), "ad insertion not blocked");
            check(call(type, "feedItem", feedArgs, media, sponsored) == null, "sponsored item survived");
            check(call(type, "feedItem", feedArgs, pivot, organic) == null, "ad pivot survived");
            check(call(type, "feedItem", feedArgs, media, organic) == media, "organic item removed");
            check(Integer.valueOf(0).equals(call(type, "commentAds", new Class<?>[]{int.class}, 1)), "comment ad not blocked");
        }, () -> {
            check(Boolean.FALSE.equals(call(type, "hide", new Class<?>[]{})), "off switch still blocks");
            check(call(type, "feedItem", feedArgs, media, sponsored) == media, "off switch removed sponsor");
            check(Integer.valueOf(1).equals(call(type, "commentAds", new Class<?>[]{int.class}, 1)), "off comment ad removed");
        });
    }

    private void reels() throws Exception {
        String type = IG + "reels.ReelsSuggestions";
        Object organic = new Item(Kind.ORGANIC), suggested = new Item(Kind.SUGGESTED_USERS);
        compare("HIDE_REELS_SUGGESTIONS", () -> {
            for (Kind kind : new Kind[]{Kind.SUGGESTED_USERS, Kind.CREATORS_YOU_MAY_FOLLOW, Kind.NETEGO_SUGGESTED_USERS, Kind.NETEGO_SUGGESTED_CREATORS})
                check(call(type, "filter", new Class<?>[]{Object.class}, new Item(kind)) == null, "suggested account survived: " + kind);
            check(call(type, "filter", new Class<?>[]{Object.class}, organic) == organic, "organic removed");
        }, () -> check(call(type, "filter", new Class<?>[]{Object.class}, suggested) == suggested, "off switch removed suggestion"));
    }

    private void inbox() throws Exception {
        String type = IG + "direct.InboxSuggestions";
        List<Unit> positive = Arrays.asList(new Unit("suggested_accounts_to_follow"), new Unit("pending_follow_requests"));
        List<Unit> ordinary = Arrays.asList(new Unit("pending_follow_requests"));
        compare("HIDE_INBOX_SUGGESTIONS", () -> {
            check(((List<?>)call(type, "units", new Class<?>[]{List.class}, positive)).isEmpty(), "suggested section survived");
            check(call(type, "units", new Class<?>[]{List.class}, ordinary) == ordinary, "ordinary section removed");
            check(positive.size() == 2, "original mutated");
        }, () -> check(call(type, "units", new Class<?>[]{List.class}, positive) == positive, "off switch removed section"));
    }

    private void profile() throws Exception {
        String type = IG + "profile.ProfileSuggestions";
        compare("HIDE_PROFILE_SUGGESTIONS", () -> {
            check(Integer.valueOf(0).equals(call(type, "inlineRow", new Class<?>[]{int.class}, 1)), "profile suggestions survived");
            check(Integer.valueOf(0).equals(call(type, "keepStandaloneRow", new Class<?>[]{})), "standalone suggestions survived");
        }, () -> {
            check(Integer.valueOf(1).equals(call(type, "inlineRow", new Class<?>[]{int.class}, 1)), "off switch removed row");
            check(Integer.valueOf(1).equals(call(type, "keepStandaloneRow", new Class<?>[]{})), "off switch removed standalone");
        });
    }

    private void partnership() throws Exception {
        String type = IG + "reels.PaidPartnershipReels";
        Class<?> readerClass = cls(type + "$Reader");
        Object reader = Proxy.newProxyInstance(readerClass.getClassLoader(), new Class<?>[]{readerClass}, (proxy, m, args) -> {
            Clip clip = (Clip) args[0];
            switch (m.getName()) {
                case "media": return clip;
                case "paidPartnership": return clip.paid;
                case "boostedStatus": return clip.boost;
                default: throw new UnsupportedOperationException(m.getName());
            }
        });
        Clip plain = new Clip(false, null), paid = new Clip(true, null), boosted = new Clip(false, "BOOSTED");
        List<Clip> input = Arrays.asList(plain, paid, boosted);
        Class<?>[] sig = {List.class, String.class, readerClass, BooleanSupplier.class};
        BooleanSupplier enabled = () -> {
            try { return Boolean.TRUE.equals(call(type, "switchedOn", new Class<?>[]{})); }
            catch (Exception e) { throw new IllegalStateException(e); }
        };
        compare("HIDE_PAID_PARTNERSHIP_REELS", () -> {
            check(Arrays.asList(plain).equals(call(type, "page", sig, input, "clips_viewer_clips_tab", reader, enabled)), "paid reel filtering failed");
            check(call(type, "page", sig, input, "direct_thread", reader, enabled) == input, "shared viewer was altered");
            check(input.size() == 3, "original mutated");
        }, () -> check(call(type, "page", sig, input, "clips_viewer_clips_tab", reader, enabled) == input, "off switch removed paid reels"));
    }

    private void notifications() throws Exception {
        String type = IG + "misc.NotificationGroups";
        Set<?> muted = (Set<?>) call(type, "muted", new Class<?>[]{});
        check(muted.contains("ig_likes") && muted.contains("ig_direct_requests") && !muted.contains("ig_direct"), "incorrect channel defaults");
        Context context = getTargetContext();
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        Notification notification = new Notification.Builder(context, "ig_likes").setContentTitle("QA fixture").build();
        // The muted positive case must return before NotificationManager is called.
        call(type, "notify", new Class<?>[]{NotificationManager.class, String.class, int.class, Notification.class},
             manager, "gramforge_fixtureqa", 91001, notification);
        String hooks = String.valueOf(call(SHARED + "diagnostics.HookStatus", "report", new Class<?>[]{}));
        check(hooks.contains("muted 1"), "positive muted counter not recorded");
    }

    private void comments() throws Exception {
        String type = "com.gramforge.CommentFilter";
        for (String hidden : new String[]{"lol", "DM me for promotions", "follow for follow", "This is so funny", "🔥🔥🔥"})
            check(Boolean.TRUE.equals(call(type, "shouldHide", new Class<?>[]{String.class}, hidden)), "formulaic comment survived: " + hidden);
        for (String kept : new String[]{"The pigeon is invoicing the sky", "I repaired my bike by replacing the chain", "That camera angle reminds me of our hike"})
            check(Boolean.FALSE.equals(call(type, "shouldHide", new Class<?>[]{String.class}, kept)), "original comment removed: " + kept);
        check(Boolean.FALSE.equals(call(type, "shouldHide", new Class<?>[]{String.class}, (Object)null)), "null text removed");
    }

    private Object commentModel(String metadata, String body, String translation, boolean translated) throws Exception {
        Class<?> model = cls(nativeType("X.062s", "X.0DfA"));
        java.lang.reflect.Constructor<?> constructor = Arrays.stream(model.getDeclaredConstructors())
                .filter(c -> c.getParameterCount() > 35).findFirst().orElseThrow(IllegalStateException::new);
        Class<?>[] types = constructor.getParameterTypes();
        Object[] args = new Object[types.length];
        for (int i = 0; i < types.length; i++) {
            if (types[i] == boolean.class) args[i] = false;
            else if (types[i] == int.class) args[i] = 0;
            else if (types[i] == long.class) args[i] = 0L;
            else if (types[i] == String.class) args[i] = "fixture";
            else if (types[i] == List.class) args[i] = java.util.Collections.emptyList();
        }
        args[25] = metadata; // A0T is metadata, not displayed text
        args[26] = body;     // A0P original body
        args[27] = translation; // A0U translated body
        if (translated) args[8] = cls(nativeType("X.0405", "X.0Cwx")).getField("A05").get(null);
        constructor.setAccessible(true);
        Object row = constructor.newInstance(args);
        check(java.util.Objects.equals(model.getField("A0P").get(row), body), "wrong model body");
        return row;
    }

    private void commentModels() throws Exception {
        String filter = "com.gramforge.CommentListFilter";
        Object spam = commentModel("opaque_metadata", "❤️", null, false);
        Object stock = commentModel("opaque_metadata", "great post", null, false);
        Object real = commentModel("lol", "The pigeon is invoicing the sky", null, false);
        Object translated = commentModel("opaque_metadata", "specific original text", "lol", true);
        Object noText = commentModel("opaque_metadata", null, null, false);
        Object mediaOnly = commentModel("opaque_metadata", "", null, false);
        Object control = new Object();
        List<Object> input = Arrays.asList(spam, real, stock, control, translated, noText, mediaOnly);
        List<?> actual = (List<?>)call(filter, "filter", new Class<?>[]{List.class}, input);
        check(actual.equals(Arrays.asList(real, control, noText, mediaOnly)), "real comment model filtering failed");
        check(input.size() == 7, "source model list modified");
        List<Object> clean = Arrays.asList(real, control, noText);
        check(call(filter, "filter", new Class<?>[]{List.class}, clean) == clean, "unchanged list replaced");
    }

    private Object synthetic(String name) throws Exception {
        // Allocate only local synthetic fixture objects, never session/account objects.
        Class<?> type = cls(name);
        check(name.equals(nativeType("X.03U8", "X.0Cvj")) || name.equals("com.instagram.user.model.User"), "unsupported fixture type");
        Class<?> unsafe = Class.forName("sun.misc.Unsafe");
        for (java.lang.reflect.Field field : unsafe.getDeclaredFields()) {
            if (field.getType() == unsafe && java.lang.reflect.Modifier.isStatic(field.getModifiers())) {
                field.setAccessible(true);
                Object allocator = field.get(null);
                return unsafe.getMethod("allocateInstance", Class.class).invoke(allocator, type);
            }
        }
        throw new IllegalStateException("synthetic allocation unavailable");
    }

    private void nativeReels() throws Exception {
        Class<?> item = cls(nativeType("X.04Dh", "X.075A"));
        Class<?> kind = cls(nativeType("X.08GF", "X.05ZE"));
        Class<?> source = cls(nativeType("X.05SW", "X.07CW"));
        Class<?> media = cls("com.instagram.feed.media.Media");
        Object seed = source.getDeclaredConstructor(kind, media, String.class)
                .newInstance(kind.getField(nativeType("A0j", "A0k")).get(null), null, null);
        Object suggested = item.getDeclaredConstructor(source, media).newInstance(seed, null);
        Object organic = item.getDeclaredConstructor().newInstance();
        java.lang.reflect.Field f = item.getField("A0e");
        check("SUGGESTED_USERS".equals(((Enum<?>)f.get(suggested)).name()), "native enum mismatch");
        String filter = IG + "reels.ReelsSuggestions";
        compare("HIDE_REELS_SUGGESTIONS", () -> {
            check(call(filter, "filter", new Class<?>[]{Object.class}, suggested) == null, "native suggestion survives");
            check(call(filter, "filter", new Class<?>[]{Object.class}, organic) == organic, "native control removed");
        }, () -> check(call(filter, "filter", new Class<?>[]{Object.class}, suggested) == suggested, "disabled setting removed native suggestion"));
    }

    private void notificationPrompts() throws Exception {
        Class<?> session = cls("com.instagram.common.session.UserSession");
        check(Boolean.FALSE.equals(call(nativeType("X.0D9I", "X.02o6"), "A00", new Class<?>[]{Context.class, session, String.class}, null, null, "direct_inbox")), "inbox prompt enabled");
        check(Boolean.FALSE.equals(call(nativeType("X.0D9I", "X.02o6"), "A00", new Class<?>[]{Context.class, session, String.class}, null, null, "notification_feed")), "activity prompt enabled");
        call(nativeType("X.0D9t", "X.02p0"), "A00", new Class<?>[]{android.app.Activity.class, android.view.View.class, session, Integer.class}, null, null, null, null);
        Class<?> surface = cls(nativeType("X.05xR", "X.04Jk"));
        check(Boolean.FALSE.equals(call(nativeType("X.05xR", "X.04Jk"), "A00", new Class<?>[]{cls(nativeType("X.02mo", "X.02mg")), session, surface}, null, null, null)), "reachability surface enabled");
        Method gate = surface.getDeclaredMethod("A01", session);
        for (Object value : surface.getEnumConstants()) check(Boolean.FALSE.equals(gate.invoke(value, (Object)null)), "surface prompt enabled");
    }

    private Object userModel(String id) throws Exception {
        Object user = synthetic("com.instagram.user.model.User");
        Class<?> data = cls(nativeType("X.02dz", "X.02dr"));
        Object record = data.getDeclaredConstructor(String.class).newInstance(id);
        // 457 stores the immutable ID directly in its constructor.
        if (!v457) data.getField("A7t").set(record, id);
        check(id.equals(data.getField(nativeType("A7t", "A82")).get(record)), "fixture record ID mismatch");
        java.lang.reflect.Field field = user.getClass().getDeclaredField("A08");
        field.setAccessible(true);
        field.set(user, record);
        check(id.equals(user.getClass().getMethod(nativeType("A7M", "A6m")).invoke(user)), "fixture user ID mismatch");
        return user;
    }

    private void nativeAuthor() throws Exception {
        Object author = userModel("10001"), other = userModel("10002");
        Object media = synthetic(nativeType("X.03U8", "X.0Cvj"));
        Class<?> product = cls("com.instagram.model.mediatype.ProductType");
        media.getClass().getField("A08").set(media, product.getField("A07").get(null));
        media.getClass().getField("A0A").set(media, author);
        Object mine = commentModel("metadata", "a specific author comment", null, false);
        Object theirs = commentModel("metadata", "a specific reader comment", null, false);
        java.lang.reflect.Field field = mine.getClass().getDeclaredField("A0D");
        field.setAccessible(true);
        field.set(mine, author);
        field.set(theirs, other);
        Object control = new Object();
        List<Object> input = Arrays.asList(mine, theirs, control);
        Method method = cls(nativeType("X.03S5", "com.instagram.comments.mvvm.viewmodel.CommentListViewModel")).getDeclaredMethod("filterReelAuthorComments", media.getClass(), List.class);
        method.setAccessible(true);
        check(Arrays.asList(theirs, control).equals(method.invoke(null, media, input)), "native author adapter failed");
        check(input.size() == 3, "source rows mutated");
        media.getClass().getField("A08").set(media, null);
        check(method.invoke(null, media, input) == input, "non-Reel comments removed");
    }

    private void followRequests() throws Exception {
        String type = IG + "profile.ProfileSuggestions";
        Class<?>[] ints = {int.class};
        compare("HIDE_FOLLOW_LIST_SUGGESTIONS", () -> {
            check(Boolean.TRUE.equals(call(type, "excludeRequestSuggestions", ints, 0)), "request query requests suggestions");
            check(Boolean.TRUE.equals(call(type, "requestSuggestionsEmpty", ints, 0)), "request suggestions section survives");
            check(Integer.valueOf(0).equals(call(type, "followList", ints, 1)), "follow list suggestions fetched");
            check(Integer.valueOf(0).equals(call(type, "suggestedTab", ints, 1)), "suggested tab survives");
        }, () -> {
            check(Boolean.FALSE.equals(call(type, "excludeRequestSuggestions", ints, 0)), "off switch changed request query");
            check(Boolean.FALSE.equals(call(type, "requestSuggestionsEmpty", ints, 0)), "off switch removed request section");
            check(Integer.valueOf(1).equals(call(type, "followList", ints, 1)), "off switch changed follow list");
            check(Integer.valueOf(1).equals(call(type, "suggestedTab", ints, 1)), "off switch removed suggested tab");
        });
    }

    private void adInjector() throws Exception {
        check(Boolean.TRUE.equals(saved(setting("HIDE_ADS"))), "ad filter disabled");
        check(Boolean.FALSE.equals(call(nativeType("X.06rM", "X.06jF"), "A02", new Class<?>[]{cls(nativeType("X.06rM", "X.06jF")), cls(nativeType("X.04Ci", "X.04Ib")), cls(nativeType("X.04zp", "X.05a3"))}, null, null, null)),
                "native ad injector did not return false");
    }

    private void androidNotifications() throws Exception {
        Context context = getTargetContext();
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        String tag = "gramforge_fixtureqa_delivery";
        Class<?>[] args = {NotificationManager.class, String.class, int.class, Notification.class};
        String[] channels = {"ig_direct", "ig_likes", "ig_direct_requests"};
        try {
            for (int i = 0; i < channels.length; i++) {
                check(manager.getNotificationChannel(channels[i]) != null, "missing native channel " + channels[i]);
                Notification notification = new Notification.Builder(context, channels[i])
                        .setSmallIcon(android.R.drawable.ic_dialog_email)
                        .setContentTitle("GramForge QA fixture").setContentText("Local test only")
                        .setOnlyAlertOnce(true).setGroup("gramforge_fixtureqa_test").setGroupAlertBehavior(Notification.GROUP_ALERT_SUMMARY).build();
                call(IG + "misc.NotificationGroups", "notify", args, manager, tag, 91300 + i, notification);
            }
            android.os.SystemClock.sleep(1200);
            Set<Integer> delivered = new java.util.HashSet<>();
            for (android.service.notification.StatusBarNotification n : manager.getActiveNotifications())
                if (tag.equals(n.getTag())) delivered.add(n.getId());
            check(delivered.equals(java.util.Collections.singleton(91300)), "unexpected delivered IDs: " + delivered);
        } finally {
            for (int i = 0; i < channels.length; i++) manager.cancel(tag, 91300 + i);
        }
    }

    private void navigation() throws Exception {
        check(Boolean.TRUE.equals(saved(setting("HIDE_HOME_TAB"))), "Home not hidden");
        check(Boolean.TRUE.equals(saved(setting("SHOW_MESSAGES_TAB"))), "Messages not shown");
        check(Boolean.FALSE.equals(saved(setting("HIDE_MESSAGES_TAB"))), "Messages hidden");
        check(Boolean.FALSE.equals(saved(setting("HIDE_REELS_TAB"))), "Reels hidden");
        check("MESSAGES".equals(String.valueOf(saved(setting("START_TAB")))), "wrong start tab");
    }

    private void author() throws Exception {
        Class<?> type = cls(nativeType("X.03S5", "com.instagram.comments.mvvm.viewmodel.CommentListViewModel"));
        Method helper = null;
        for (Method m : type.getDeclaredMethods()) if (m.getName().equals("filterReelAuthorComments")) helper = m;
        check(helper != null, "author-comment adapter missing");
        helper.setAccessible(true);
        List<Object> input = Arrays.asList(new Object());
        check(helper.invoke(null, null, input) == input, "null-media path changed list");

        Method core = type.getDeclaredMethod("filterReelAuthorCommentsById", String.class, List.class, List.class);
        core.setAccessible(true);
        List<String> rows = Arrays.asList("author comment", "other comment", "reply control", "author reply", "unknown author");
        List<String> ids = Arrays.asList("author", "other", null, "author", null);
        List<String> expected = Arrays.asList("other comment", "reply control", "unknown author");
        check(expected.equals(core.invoke(null, "author", rows, ids)), "author rows were not removed");
        check(rows.size() == 5 && ids.size() == 5, "source list changed");
        check(core.invoke(null, "someone else", rows, ids) == rows, "non-author rows changed");
        check(core.invoke(null, "", rows, ids) == rows, "unknown media author changed rows");
        check(core.invoke(null, "author", rows, Arrays.asList("author")) == rows, "incomplete metadata changed rows");
    }
}
