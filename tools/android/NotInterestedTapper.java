package com.gramforge;

import android.app.Activity;
import android.app.Dialog;
import android.content.Context;
import android.content.ContextWrapper;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;
import android.view.View;
import android.view.ViewGroup;
import android.view.ViewParent;
import android.view.ViewTreeObserver;
import android.view.Window;
import android.widget.AbsListView;
import android.widget.TextView;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.IdentityHashMap;
import java.util.List;

/**
 * Picks "Not interested" in the Reels More menu without the menu ever being seen.
 *
 * Instagram's own menu still opens, so its own Not interested action runs. Every
 * frame of the menu's window is checked just before it is drawn: the menu's layer
 * is made fully transparent on the first frame it exists, the row is chosen as
 * soon as it is laid out (scrolling the hidden list when the row is further down),
 * and the layer stays transparent until Instagram removes it. If the row never
 * turns up, the menu is shown again so the button still does something.
 */
public final class NotInterestedTapper {
    private static final String TAG = "GramForge";
    private static final String TARGET = "Not interested";
    /** How long a menu may stay hidden while its row is looked for. */
    private static final long FIND_MS = 1500L;
    /** How long a chosen menu may take to leave before it is shown again. */
    private static final long LEAVE_MS = 1200L;
    /** How long to wait for a menu that never opens. */
    private static final long OPEN_MS = 2500L;

    private NotInterestedTapper() {}

    public static void schedule(View origin) {
        if (origin == null) return;
        try {
            Activity activity = activityOf(origin.getContext());
            Window window = activity == null ? null : activity.getWindow();
            View root = window != null ? window.getDecorView() : origin.getRootView();
            if (root == null) return;
            new Session(activity, root, origin).start();
        } catch (RuntimeException error) {
            Log.w(TAG, "Not interested could not start", error);
        }
    }

    private static final class Session implements ViewTreeObserver.OnPreDrawListener, Runnable {
        private final Activity activity;
        private final View root;
        private final View origin;
        private final Handler handler = new Handler(Looper.getMainLooper());
        private final IdentityHashMap<View, Boolean> before = new IdentityHashMap<>();
        /** Hidden views and the alpha Instagram last gave each of them. */
        private final IdentityHashMap<View, Float> hidden = new IdentityHashMap<>();
        private final long started = SystemClock.uptimeMillis();
        private ViewTreeObserver observer;
        private View layer;
        private long seen;
        private long chosen;
        private int frames;
        private int scrolls;
        private boolean clickPending;
        private boolean done;
        private String path = "";
        private boolean hiddenBeforeDraw;

        Session(Activity activity, View root, View origin) {
            this.activity = activity;
            this.root = root;
            this.origin = origin;
        }

        void start() {
            remember(root, 0);
            observer = root.getViewTreeObserver();
            observer.addOnPreDrawListener(this);
            // A frame is not guaranteed while nothing changes, so poll as well.
            handler.post(this);
        }

        @Override public boolean onPreDraw() {
            try {
                return step(true);
            } catch (RuntimeException error) {
                Log.w(TAG, "Not interested menu lookup failed", error);
                finish(true);
                return true;
            }
        }

        @Override public void run() {
            if (done) return;
            try {
                step(false);
            } catch (RuntimeException error) {
                Log.w(TAG, "Not interested menu lookup failed", error);
                finish(true);
                return;
            }
            if (!done) handler.postDelayed(this, 16L);
        }

        /** Returns false to drop a frame that would show the menu before it was hidden. */
        private boolean step(boolean drawing) {
            if (done) return true;
            if (drawing) frames++;
            long now = SystemClock.uptimeMillis();
            if (chosen != 0) {
                conceal();
                if (layer == null || !layer.isAttachedToWindow() || !layer.isShown() || !hasFresh(layer, 0)) {
                    Log.i(TAG, "Native Not interested chosen (" + path + ", " + (chosen - started) + " ms, "
                            + frames + " frames, " + scrolls + " scrolls, hidden before first draw: "
                            + hiddenBeforeDraw + ")");
                    finish(false);
                } else if (now - chosen > LEAVE_MS) {
                    Log.w(TAG, "Not interested menu stayed open");
                    finish(true);
                }
                return true;
            }
            View found = layer == null ? findLayer() : layer;
            if (found == null) {
                if (now - started > OPEN_MS) finish(true);
                return true;
            }
            boolean fresh = layer == null;
            if (fresh) {
                layer = found;
                seen = now;
                // Found in a pre-draw: this frame is dropped below, so the menu was never drawn.
                hiddenBeforeDraw = drawing || !layer.isLaidOut();
            }
            conceal();
            if (!clickPending) {
                final View row = clickableRow(layer);
                if (row != null) {
                    clickPending = true;
                    // Click once this traversal is over, never in the middle of it.
                    handler.postAtFrontOfQueue(new Runnable() {
                        @Override public void run() {
                            clickPending = false;
                            if (done || chosen != 0) return;
                            if (row.isAttachedToWindow() && row.performClick()) {
                                chosen = SystemClock.uptimeMillis();
                                step(false);
                            }
                        }
                    });
                } else if (scroll(layer)) {
                    scrolls++;
                } else if (now - seen > FIND_MS) {
                    Log.w(TAG, "Not interested menu not found");
                    finish(true);
                    return true;
                }
            }
            // The layer was found during this frame's pre-draw: skip the frame so
            // nothing drawn before the alpha change can reach the screen.
            return !(drawing && fresh);
        }

        /** The topmost new view holding Instagram's menu, outside the Reel itself. */
        private View findLayer() {
            View sheet = actionSheet();
            path = "action sheet";
            if (sheet == null) {
                sheet = textRow(root, 0);
                path = "overlay";
            }
            if (sheet == null) {
                sheet = dialogRow();
                path = "dialog";
            }
            if (sheet == null) return null;
            if (sheet.getRootView() != root) return sheet.getRootView();
            View top = sheet;
            ViewParent parent = top.getParent();
            while (parent instanceof View && parent != root && !contains((View) parent, origin)) {
                top = (View) parent;
                parent = top.getParent();
            }
            return top;
        }

        private View actionSheet() {
            if (activity == null) return null;
            int id = activity.getResources().getIdentifier("action_sheet_container", "id", activity.getPackageName());
            View sheet = id == 0 ? null : root.findViewById(id);
            return sheet != null && sheet.isAttachedToWindow() && sheet.getVisibility() == View.VISIBLE ? sheet : null;
        }

        private View dialogRow() {
            if (activity == null) return null;
            Dialog dialog = dialog(call(activity, "getSupportFragmentManager"), 0);
            Window window = dialog == null ? null : dialog.getWindow();
            return window == null ? null : window.getDecorView();
        }

        /** Hides the layer, and anything new beside it such as its dimmed backdrop. */
        private void conceal() {
            if (layer == null) return;
            hide(layer);
            ViewParent parent = layer.getParent();
            if (parent instanceof ViewGroup) {
                ViewGroup group = (ViewGroup) parent;
                for (int i = 0; i < group.getChildCount(); i++) {
                    View sibling = group.getChildAt(i);
                    if (sibling != layer && !before.containsKey(sibling) && !contains(sibling, origin)) hide(sibling);
                }
            }
        }

        private void hide(View view) {
            float alpha = view.getAlpha();
            if (alpha != 0f || !hidden.containsKey(view)) hidden.put(view, alpha);
            if (alpha != 0f) view.setAlpha(0f);
        }

        private void finish(boolean show) {
            if (done) return;
            done = true;
            handler.removeCallbacks(this);
            // Restore every view, attached or not: Instagram may reuse a menu view later.
            for (java.util.Map.Entry<View, Float> entry : hidden.entrySet()) {
                View view = entry.getKey();
                float alpha = entry.getValue();
                view.setAlpha(view == layer && alpha == 0f ? 1f : alpha);
            }
            hidden.clear();
            ViewTreeObserver live = observer != null && observer.isAlive() ? observer : root.getViewTreeObserver();
            if (live.isAlive()) live.removeOnPreDrawListener(this);
        }

        /** Whether anything Instagram added for the menu is still showing in the layer. */
        private boolean hasFresh(View view, int depth) {
            if (view == null || depth > 40 || view.getVisibility() != View.VISIBLE) return false;
            if (!before.containsKey(view)) return true;
            if (view instanceof ViewGroup) {
                ViewGroup group = (ViewGroup) view;
                for (int i = 0; i < group.getChildCount(); i++) if (hasFresh(group.getChildAt(i), depth + 1)) return true;
            }
            return false;
        }

        private void remember(View view, int depth) {
            if (view == null || depth > 60) return;
            before.put(view, Boolean.TRUE);
            if (view instanceof ViewGroup) {
                ViewGroup group = (ViewGroup) view;
                for (int i = 0; i < group.getChildCount(); i++) remember(group.getChildAt(i), depth + 1);
            }
        }

        /** Scrolls the hidden menu's list one page further, if it can go further. */
        private boolean scroll(View view) {
            List<View> lists = new ArrayList<>();
            scrollables(view, 0, lists);
            for (View list : lists) {
                if (list.canScrollVertically(1)) {
                    int step = Math.max(list.getHeight() / 2, 1);
                    if (list instanceof AbsListView) ((AbsListView) list).scrollListBy(step);
                    else list.scrollBy(0, step);
                    return true;
                }
            }
            return false;
        }

        private void scrollables(View view, int depth, List<View> out) {
            if (view == null || depth > 30 || view.getVisibility() != View.VISIBLE) return;
            if (view.canScrollVertically(1) || view.canScrollVertically(-1)) out.add(view);
            if (view instanceof ViewGroup) {
                ViewGroup group = (ViewGroup) view;
                for (int i = 0; i < group.getChildCount(); i++) scrollables(group.getChildAt(i), depth + 1, out);
            }
        }

        /** The menu's "Not interested" text, ignoring the Reel and everything that was already there. */
        private View textRow(View view, int depth) {
            if (view == null || depth > 40 || view.getVisibility() != View.VISIBLE || view == origin) return null;
            if (view instanceof TextView && !before.containsKey(view)) {
                CharSequence text = ((TextView) view).getText();
                if (text != null && TARGET.equalsIgnoreCase(text.toString().trim())) return view;
            }
            if (view instanceof ViewGroup) {
                ViewGroup group = (ViewGroup) view;
                for (int i = group.getChildCount() - 1; i >= 0; i--) {
                    View found = textRow(group.getChildAt(i), depth + 1);
                    if (found != null) return found;
                }
            }
            return null;
        }

        private View clickableRow(View scope) {
            View text = textRow(scope, 0);
            for (View target = text; target != null; ) {
                if (target.isClickable() && target.isEnabled()) return target;
                if (target == scope) break;
                ViewParent parent = target.getParent();
                target = parent instanceof View ? (View) parent : null;
            }
            return null;
        }
    }

    private static boolean contains(View group, View view) {
        if (view == null) return false;
        for (View node = view; node != null; ) {
            if (node == group) return true;
            ViewParent parent = node.getParent();
            node = parent instanceof View ? (View) parent : null;
        }
        return false;
    }

    private static Dialog dialog(Object manager, int depth) {
        if (depth > 4) return null;
        Object list = call(manager, "getFragments");
        if (!(list instanceof List)) return null;
        for (Object fragment : (List<?>) list) {
            if (fragment == null) continue;
            Object dialog = call(fragment, "getDialog");
            if (dialog instanceof Dialog && ((Dialog) dialog).isShowing()) {
                Window window = ((Dialog) dialog).getWindow();
                if (window != null && hasTarget(window.getDecorView(), 0)) return (Dialog) dialog;
            }
            Dialog child = dialog(call(fragment, "getChildFragmentManager"), depth + 1);
            if (child != null) return child;
        }
        return null;
    }

    private static boolean hasTarget(View view, int depth) {
        if (view == null || depth > 40) return false;
        if (view instanceof TextView) {
            CharSequence text = ((TextView) view).getText();
            if (text != null && TARGET.equalsIgnoreCase(text.toString().trim())) return true;
        }
        if (view instanceof ViewGroup) {
            ViewGroup group = (ViewGroup) view;
            for (int i = 0; i < group.getChildCount(); i++) if (hasTarget(group.getChildAt(i), depth + 1)) return true;
        }
        return false;
    }

    private static Activity activityOf(Context context) {
        for (int i = 0; i < 12 && context != null; ++i) {
            if (context instanceof Activity) return (Activity) context;
            if (!(context instanceof ContextWrapper)) break;
            Context next = ((ContextWrapper) context).getBaseContext();
            if (next == context) break;
            context = next;
        }
        return null;
    }

    private static Object call(Object object, String name) {
        if (object == null) return null;
        try {
            Method method = object.getClass().getMethod(name);
            return method.invoke(object);
        } catch (ReflectiveOperationException | SecurityException ignored) {
            return null;
        }
    }
}
