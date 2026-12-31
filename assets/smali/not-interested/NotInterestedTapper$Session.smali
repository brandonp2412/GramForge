.class final Lcom/gramforge/NotInterestedTapper$Session;
.super Ljava/lang/Object;
.source "NotInterestedTapper.java"

# interfaces
.implements Landroid/view/ViewTreeObserver$OnPreDrawListener;
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingClass;
    value = Lcom/gramforge/NotInterestedTapper;
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x1a
    name = "Session"
.end annotation


# instance fields
.field private final activity:Landroid/app/Activity;

.field private final before:Ljava/util/IdentityHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/IdentityHashMap<",
            "Landroid/view/View;",
            "Ljava/lang/Boolean;",
            ">;"
        }
    .end annotation
.end field

.field private chosen:J

.field private clickPending:Z

.field private done:Z

.field private frames:I

.field private final handler:Landroid/os/Handler;

.field private final hidden:Ljava/util/IdentityHashMap;
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "Ljava/util/IdentityHashMap<",
            "Landroid/view/View;",
            "Ljava/lang/Float;",
            ">;"
        }
    .end annotation
.end field

.field private hiddenBeforeDraw:Z

.field private layer:Landroid/view/View;

.field private observer:Landroid/view/ViewTreeObserver;

.field private final origin:Landroid/view/View;

.field private path:Ljava/lang/String;

.field private final root:Landroid/view/View;

.field private scrolls:I

.field private seen:J

.field private final started:J


# direct methods
.method constructor <init>(Landroid/app/Activity;Landroid/view/View;Landroid/view/View;)V
    .locals 2

    .line 78
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    .line 62
    new-instance v0, Landroid/os/Handler;

    invoke-static {}, Landroid/os/Looper;->getMainLooper()Landroid/os/Looper;

    move-result-object v1

    invoke-direct {v0, v1}, Landroid/os/Handler;-><init>(Landroid/os/Looper;)V

    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->handler:Landroid/os/Handler;

    .line 63
    new-instance v0, Ljava/util/IdentityHashMap;

    invoke-direct {v0}, Ljava/util/IdentityHashMap;-><init>()V

    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->before:Ljava/util/IdentityHashMap;

    .line 65
    new-instance v0, Ljava/util/IdentityHashMap;

    invoke-direct {v0}, Ljava/util/IdentityHashMap;-><init>()V

    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->hidden:Ljava/util/IdentityHashMap;

    .line 66
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v0

    iput-wide v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->started:J

    .line 75
    const-string v0, ""

    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->path:Ljava/lang/String;

    .line 79
    iput-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    .line 80
    iput-object p2, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    .line 81
    iput-object p3, p0, Lcom/gramforge/NotInterestedTapper$Session;->origin:Landroid/view/View;

    .line 82
    return-void
.end method

.method static synthetic access$002(Lcom/gramforge/NotInterestedTapper$Session;Z)Z
    .locals 0

    .line 58
    iput-boolean p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->clickPending:Z

    return p1
.end method

.method static synthetic access$100(Lcom/gramforge/NotInterestedTapper$Session;)Z
    .locals 0

    .line 58
    iget-boolean p0, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    return p0
.end method

.method static synthetic access$200(Lcom/gramforge/NotInterestedTapper$Session;)J
    .locals 2

    .line 58
    iget-wide v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->chosen:J

    return-wide v0
.end method

.method static synthetic access$202(Lcom/gramforge/NotInterestedTapper$Session;J)J
    .locals 0

    .line 58
    iput-wide p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->chosen:J

    return-wide p1
.end method

.method static synthetic access$300(Lcom/gramforge/NotInterestedTapper$Session;Z)Z
    .locals 0

    .line 58
    invoke-direct {p0, p1}, Lcom/gramforge/NotInterestedTapper$Session;->step(Z)Z

    move-result p0

    return p0
.end method

.method private actionSheet()Landroid/view/View;
    .locals 5

    .line 197
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    const/4 v1, 0x0

    if-nez v0, :cond_0

    return-object v1

    .line 198
    :cond_0
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    invoke-virtual {v0}, Landroid/app/Activity;->getResources()Landroid/content/res/Resources;

    move-result-object v0

    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    invoke-virtual {v2}, Landroid/app/Activity;->getPackageName()Ljava/lang/String;

    move-result-object v2

    const-string v3, "action_sheet_container"

    const-string v4, "id"

    invoke-virtual {v0, v3, v4, v2}, Landroid/content/res/Resources;->getIdentifier(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)I

    move-result v0

    .line 199
    if-nez v0, :cond_1

    move-object v0, v1

    goto :goto_0

    :cond_1
    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    invoke-virtual {v2, v0}, Landroid/view/View;->findViewById(I)Landroid/view/View;

    move-result-object v0

    .line 200
    :goto_0
    if-eqz v0, :cond_2

    invoke-virtual {v0}, Landroid/view/View;->isAttachedToWindow()Z

    move-result v2

    if-eqz v2, :cond_2

    invoke-virtual {v0}, Landroid/view/View;->getVisibility()I

    move-result v2

    if-nez v2, :cond_2

    move-object v1, v0

    :cond_2
    return-object v1
.end method

.method private clickableRow(Landroid/view/View;)Landroid/view/View;
    .locals 3

    .line 307
    const/4 v0, 0x0

    invoke-direct {p0, p1, v0}, Lcom/gramforge/NotInterestedTapper$Session;->textRow(Landroid/view/View;I)Landroid/view/View;

    move-result-object v0

    .line 308
    nop

    :goto_0
    const/4 v1, 0x0

    if-eqz v0, :cond_3

    .line 309
    invoke-virtual {v0}, Landroid/view/View;->isClickable()Z

    move-result v2

    if-eqz v2, :cond_0

    invoke-virtual {v0}, Landroid/view/View;->isEnabled()Z

    move-result v2

    if-eqz v2, :cond_0

    return-object v0

    .line 310
    :cond_0
    if-ne v0, p1, :cond_1

    goto :goto_2

    .line 311
    :cond_1
    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    .line 312
    instance-of v2, v0, Landroid/view/View;

    if-eqz v2, :cond_2

    check-cast v0, Landroid/view/View;

    goto :goto_1

    :cond_2
    move-object v0, v1

    .line 313
    :goto_1
    goto :goto_0

    .line 314
    :cond_3
    :goto_2
    return-object v1
.end method

.method private conceal()V
    .locals 4

    .line 212
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-nez v0, :cond_0

    return-void

    .line 213
    :cond_0
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->hide(Landroid/view/View;)V

    .line 214
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    .line 215
    instance-of v1, v0, Landroid/view/ViewGroup;

    if-eqz v1, :cond_2

    .line 216
    check-cast v0, Landroid/view/ViewGroup;

    .line 217
    const/4 v1, 0x0

    :goto_0
    invoke-virtual {v0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v2

    if-ge v1, v2, :cond_2

    .line 218
    invoke-virtual {v0, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v2

    .line 219
    iget-object v3, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-eq v2, v3, :cond_1

    iget-object v3, p0, Lcom/gramforge/NotInterestedTapper$Session;->before:Ljava/util/IdentityHashMap;

    invoke-virtual {v3, v2}, Ljava/util/IdentityHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v3

    if-nez v3, :cond_1

    iget-object v3, p0, Lcom/gramforge/NotInterestedTapper$Session;->origin:Landroid/view/View;

    invoke-static {v2, v3}, Lcom/gramforge/NotInterestedTapper;->access$400(Landroid/view/View;Landroid/view/View;)Z

    move-result v3

    if-nez v3, :cond_1

    invoke-direct {p0, v2}, Lcom/gramforge/NotInterestedTapper$Session;->hide(Landroid/view/View;)V

    .line 217
    :cond_1
    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    .line 222
    :cond_2
    return-void
.end method

.method private dialogRow()Landroid/view/View;
    .locals 3

    .line 204
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    const/4 v1, 0x0

    if-nez v0, :cond_0

    return-object v1

    .line 205
    :cond_0
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->activity:Landroid/app/Activity;

    const-string v2, "getSupportFragmentManager"

    invoke-static {v0, v2}, Lcom/gramforge/NotInterestedTapper;->access$500(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    const/4 v2, 0x0

    invoke-static {v0, v2}, Lcom/gramforge/NotInterestedTapper;->access$600(Ljava/lang/Object;I)Landroid/app/Dialog;

    move-result-object v0

    .line 206
    if-nez v0, :cond_1

    move-object v0, v1

    goto :goto_0

    :cond_1
    invoke-virtual {v0}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v0

    .line 207
    :goto_0
    if-nez v0, :cond_2

    goto :goto_1

    :cond_2
    invoke-virtual {v0}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v1

    :goto_1
    return-object v1
.end method

.method private findLayer()Landroid/view/View;
    .locals 4

    .line 175
    invoke-direct {p0}, Lcom/gramforge/NotInterestedTapper$Session;->actionSheet()Landroid/view/View;

    move-result-object v0

    .line 176
    const-string v1, "action sheet"

    iput-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->path:Ljava/lang/String;

    .line 177
    if-nez v0, :cond_0

    .line 178
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    const/4 v1, 0x0

    invoke-direct {p0, v0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->textRow(Landroid/view/View;I)Landroid/view/View;

    move-result-object v0

    .line 179
    const-string v1, "overlay"

    iput-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->path:Ljava/lang/String;

    .line 181
    :cond_0
    if-nez v0, :cond_1

    .line 182
    invoke-direct {p0}, Lcom/gramforge/NotInterestedTapper$Session;->dialogRow()Landroid/view/View;

    move-result-object v0

    .line 183
    const-string v1, "dialog"

    iput-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->path:Ljava/lang/String;

    .line 185
    :cond_1
    if-nez v0, :cond_2

    const/4 v0, 0x0

    return-object v0

    .line 186
    :cond_2
    invoke-virtual {v0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v1

    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    if-eq v1, v2, :cond_3

    invoke-virtual {v0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v0

    return-object v0

    .line 187
    :cond_3
    nop

    .line 188
    invoke-virtual {v0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v1

    .line 189
    :goto_0
    instance-of v2, v1, Landroid/view/View;

    if-eqz v2, :cond_4

    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    if-eq v1, v2, :cond_4

    check-cast v1, Landroid/view/View;

    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->origin:Landroid/view/View;

    invoke-static {v1, v2}, Lcom/gramforge/NotInterestedTapper;->access$400(Landroid/view/View;Landroid/view/View;)Z

    move-result v2

    if-nez v2, :cond_4

    .line 190
    nop

    .line 191
    invoke-virtual {v1}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object v0

    move-object v3, v1

    move-object v1, v0

    move-object v0, v3

    goto :goto_0

    .line 193
    :cond_4
    return-object v0
.end method

.method private finish(Z)V
    .locals 3

    .line 231
    iget-boolean p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    if-eqz p1, :cond_0

    return-void

    .line 232
    :cond_0
    const/4 p1, 0x1

    iput-boolean p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    .line 233
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->handler:Landroid/os/Handler;

    invoke-virtual {p1, p0}, Landroid/os/Handler;->removeCallbacks(Ljava/lang/Runnable;)V

    .line 235
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->hidden:Ljava/util/IdentityHashMap;

    invoke-virtual {p1}, Ljava/util/IdentityHashMap;->entrySet()Ljava/util/Set;

    move-result-object p1

    invoke-interface {p1}, Ljava/util/Set;->iterator()Ljava/util/Iterator;

    move-result-object p1

    :goto_0
    invoke-interface {p1}, Ljava/util/Iterator;->hasNext()Z

    move-result v0

    if-eqz v0, :cond_2

    invoke-interface {p1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/util/Map$Entry;

    .line 236
    invoke-interface {v0}, Ljava/util/Map$Entry;->getKey()Ljava/lang/Object;

    move-result-object v1

    check-cast v1, Landroid/view/View;

    .line 237
    invoke-interface {v0}, Ljava/util/Map$Entry;->getValue()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Ljava/lang/Float;

    invoke-virtual {v0}, Ljava/lang/Float;->floatValue()F

    move-result v0

    .line 238
    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-ne v1, v2, :cond_1

    const/4 v2, 0x0

    cmpl-float v2, v0, v2

    if-nez v2, :cond_1

    const/high16 v0, 0x3f800000    # 1.0f

    :cond_1
    invoke-virtual {v1, v0}, Landroid/view/View;->setAlpha(F)V

    .line 239
    goto :goto_0

    .line 240
    :cond_2
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->hidden:Ljava/util/IdentityHashMap;

    invoke-virtual {p1}, Ljava/util/IdentityHashMap;->clear()V

    .line 241
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->observer:Landroid/view/ViewTreeObserver;

    if-eqz p1, :cond_3

    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->observer:Landroid/view/ViewTreeObserver;

    invoke-virtual {p1}, Landroid/view/ViewTreeObserver;->isAlive()Z

    move-result p1

    if-eqz p1, :cond_3

    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->observer:Landroid/view/ViewTreeObserver;

    goto :goto_1

    :cond_3
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    invoke-virtual {p1}, Landroid/view/View;->getViewTreeObserver()Landroid/view/ViewTreeObserver;

    move-result-object p1

    .line 242
    :goto_1
    invoke-virtual {p1}, Landroid/view/ViewTreeObserver;->isAlive()Z

    move-result v0

    if-eqz v0, :cond_4

    invoke-virtual {p1, p0}, Landroid/view/ViewTreeObserver;->removeOnPreDrawListener(Landroid/view/ViewTreeObserver$OnPreDrawListener;)V

    .line 243
    :cond_4
    return-void
.end method

.method private hasFresh(Landroid/view/View;I)Z
    .locals 5

    .line 247
    const/4 v0, 0x0

    if-eqz p1, :cond_4

    const/16 v1, 0x28

    if-gt p2, v1, :cond_4

    invoke-virtual {p1}, Landroid/view/View;->getVisibility()I

    move-result v1

    if-eqz v1, :cond_0

    goto :goto_1

    .line 248
    :cond_0
    iget-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->before:Ljava/util/IdentityHashMap;

    invoke-virtual {v1, p1}, Ljava/util/IdentityHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    const/4 v2, 0x1

    if-nez v1, :cond_1

    return v2

    .line 249
    :cond_1
    instance-of v1, p1, Landroid/view/ViewGroup;

    if-eqz v1, :cond_3

    .line 250
    check-cast p1, Landroid/view/ViewGroup;

    .line 251
    move v1, v0

    :goto_0
    invoke-virtual {p1}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v3

    if-ge v1, v3, :cond_3

    invoke-virtual {p1, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v3

    add-int/lit8 v4, p2, 0x1

    invoke-direct {p0, v3, v4}, Lcom/gramforge/NotInterestedTapper$Session;->hasFresh(Landroid/view/View;I)Z

    move-result v3

    if-eqz v3, :cond_2

    return v2

    :cond_2
    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    .line 253
    :cond_3
    return v0

    .line 247
    :cond_4
    :goto_1
    return v0
.end method

.method private hide(Landroid/view/View;)V
    .locals 4

    .line 225
    invoke-virtual {p1}, Landroid/view/View;->getAlpha()F

    move-result v0

    .line 226
    const/4 v1, 0x0

    cmpl-float v2, v0, v1

    if-nez v2, :cond_0

    iget-object v3, p0, Lcom/gramforge/NotInterestedTapper$Session;->hidden:Ljava/util/IdentityHashMap;

    invoke-virtual {v3, p1}, Ljava/util/IdentityHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v3

    if-nez v3, :cond_1

    :cond_0
    iget-object v3, p0, Lcom/gramforge/NotInterestedTapper$Session;->hidden:Ljava/util/IdentityHashMap;

    invoke-static {v0}, Ljava/lang/Float;->valueOf(F)Ljava/lang/Float;

    move-result-object v0

    invoke-virtual {v3, p1, v0}, Ljava/util/IdentityHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 227
    :cond_1
    if-eqz v2, :cond_2

    invoke-virtual {p1, v1}, Landroid/view/View;->setAlpha(F)V

    .line 228
    :cond_2
    return-void
.end method

.method private remember(Landroid/view/View;I)V
    .locals 3

    .line 257
    if-eqz p1, :cond_2

    const/16 v0, 0x3c

    if-le p2, v0, :cond_0

    goto :goto_1

    .line 258
    :cond_0
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->before:Ljava/util/IdentityHashMap;

    sget-object v1, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;

    invoke-virtual {v0, p1, v1}, Ljava/util/IdentityHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    .line 259
    instance-of v0, p1, Landroid/view/ViewGroup;

    if-eqz v0, :cond_1

    .line 260
    check-cast p1, Landroid/view/ViewGroup;

    .line 261
    const/4 v0, 0x0

    :goto_0
    invoke-virtual {p1}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v1

    if-ge v0, v1, :cond_1

    invoke-virtual {p1, v0}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v1

    add-int/lit8 v2, p2, 0x1

    invoke-direct {p0, v1, v2}, Lcom/gramforge/NotInterestedTapper$Session;->remember(Landroid/view/View;I)V

    add-int/lit8 v0, v0, 0x1

    goto :goto_0

    .line 263
    :cond_1
    return-void

    .line 257
    :cond_2
    :goto_1
    return-void
.end method

.method private scroll(Landroid/view/View;)Z
    .locals 4

    .line 267
    new-instance v0, Ljava/util/ArrayList;

    invoke-direct {v0}, Ljava/util/ArrayList;-><init>()V

    .line 268
    const/4 v1, 0x0

    invoke-direct {p0, p1, v1, v0}, Lcom/gramforge/NotInterestedTapper$Session;->scrollables(Landroid/view/View;ILjava/util/List;)V

    .line 269
    invoke-interface {v0}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object p1

    :goto_0
    invoke-interface {p1}, Ljava/util/Iterator;->hasNext()Z

    move-result v0

    if-eqz v0, :cond_2

    invoke-interface {p1}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v0

    check-cast v0, Landroid/view/View;

    .line 270
    const/4 v2, 0x1

    invoke-virtual {v0, v2}, Landroid/view/View;->canScrollVertically(I)Z

    move-result v3

    if-eqz v3, :cond_1

    .line 271
    invoke-virtual {v0}, Landroid/view/View;->getHeight()I

    move-result p1

    div-int/lit8 p1, p1, 0x2

    invoke-static {p1, v2}, Ljava/lang/Math;->max(II)I

    move-result p1

    .line 272
    instance-of v3, v0, Landroid/widget/AbsListView;

    if-eqz v3, :cond_0

    check-cast v0, Landroid/widget/AbsListView;

    invoke-virtual {v0, p1}, Landroid/widget/AbsListView;->scrollListBy(I)V

    goto :goto_1

    .line 273
    :cond_0
    invoke-virtual {v0, v1, p1}, Landroid/view/View;->scrollBy(II)V

    .line 274
    :goto_1
    return v2

    .line 276
    :cond_1
    goto :goto_0

    .line 277
    :cond_2
    return v1
.end method

.method private scrollables(Landroid/view/View;ILjava/util/List;)V
    .locals 4
    .annotation system Ldalvik/annotation/Signature;
        value = {
            "(",
            "Landroid/view/View;",
            "I",
            "Ljava/util/List<",
            "Landroid/view/View;",
            ">;)V"
        }
    .end annotation

    .line 281
    if-eqz p1, :cond_4

    const/16 v0, 0x1e

    if-gt p2, v0, :cond_4

    invoke-virtual {p1}, Landroid/view/View;->getVisibility()I

    move-result v0

    if-eqz v0, :cond_0

    goto :goto_1

    .line 282
    :cond_0
    const/4 v0, 0x1

    invoke-virtual {p1, v0}, Landroid/view/View;->canScrollVertically(I)Z

    move-result v1

    if-nez v1, :cond_1

    const/4 v1, -0x1

    invoke-virtual {p1, v1}, Landroid/view/View;->canScrollVertically(I)Z

    move-result v1

    if-eqz v1, :cond_2

    :cond_1
    invoke-interface {p3, p1}, Ljava/util/List;->add(Ljava/lang/Object;)Z

    .line 283
    :cond_2
    instance-of v1, p1, Landroid/view/ViewGroup;

    if-eqz v1, :cond_3

    .line 284
    check-cast p1, Landroid/view/ViewGroup;

    .line 285
    const/4 v1, 0x0

    :goto_0
    invoke-virtual {p1}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v2

    if-ge v1, v2, :cond_3

    invoke-virtual {p1, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v2

    add-int/lit8 v3, p2, 0x1

    invoke-direct {p0, v2, v3, p3}, Lcom/gramforge/NotInterestedTapper$Session;->scrollables(Landroid/view/View;ILjava/util/List;)V

    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    .line 287
    :cond_3
    return-void

    .line 281
    :cond_4
    :goto_1
    return-void
.end method

.method private step(Z)Z
    .locals 9

    .line 116
    iget-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    const/4 v1, 0x1

    if-eqz v0, :cond_0

    return v1

    .line 117
    :cond_0
    if-eqz p1, :cond_1

    iget v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->frames:I

    add-int/2addr v0, v1

    iput v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->frames:I

    .line 118
    :cond_1
    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v2

    .line 119
    iget-wide v4, p0, Lcom/gramforge/NotInterestedTapper$Session;->chosen:J

    const-wide/16 v6, 0x0

    cmp-long v0, v4, v6

    const-string v4, "GramForge"

    const/4 v5, 0x0

    if-eqz v0, :cond_5

    .line 120
    invoke-direct {p0}, Lcom/gramforge/NotInterestedTapper$Session;->conceal()V

    .line 121
    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-eqz p1, :cond_3

    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-virtual {p1}, Landroid/view/View;->isAttachedToWindow()Z

    move-result p1

    if-eqz p1, :cond_3

    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-virtual {p1}, Landroid/view/View;->isShown()Z

    move-result p1

    if-eqz p1, :cond_3

    iget-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-direct {p0, p1, v5}, Lcom/gramforge/NotInterestedTapper$Session;->hasFresh(Landroid/view/View;I)Z

    move-result p1

    if-nez p1, :cond_2

    goto :goto_0

    .line 126
    :cond_2
    iget-wide v5, p0, Lcom/gramforge/NotInterestedTapper$Session;->chosen:J

    sub-long/2addr v2, v5

    const-wide/16 v5, 0x4b0

    cmp-long p1, v2, v5

    if-lez p1, :cond_4

    .line 127
    const-string p1, "Not interested menu stayed open"

    invoke-static {v4, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    .line 128
    invoke-direct {p0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    goto :goto_1

    .line 122
    :cond_3
    :goto_0
    new-instance p1, Ljava/lang/StringBuilder;

    invoke-direct {p1}, Ljava/lang/StringBuilder;-><init>()V

    const-string v0, "Native Not interested chosen ("

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->path:Ljava/lang/String;

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    const-string v0, ", "

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    iget-wide v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->chosen:J

    iget-wide v6, p0, Lcom/gramforge/NotInterestedTapper$Session;->started:J

    sub-long/2addr v2, v6

    invoke-virtual {p1, v2, v3}, Ljava/lang/StringBuilder;->append(J)Ljava/lang/StringBuilder;

    move-result-object p1

    const-string v0, " ms, "

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    iget v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->frames:I

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    move-result-object p1

    const-string v0, " frames, "

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    iget v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->scrolls:I

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(I)Ljava/lang/StringBuilder;

    move-result-object p1

    const-string v0, " scrolls, hidden before first draw: "

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    iget-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->hiddenBeforeDraw:Z

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Z)Ljava/lang/StringBuilder;

    move-result-object p1

    const-string v0, ")"

    invoke-virtual {p1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    move-result-object p1

    invoke-virtual {p1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object p1

    invoke-static {v4, p1}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    .line 125
    invoke-direct {p0, v5}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    .line 130
    :cond_4
    :goto_1
    return v1

    .line 132
    :cond_5
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-nez v0, :cond_6

    invoke-direct {p0}, Lcom/gramforge/NotInterestedTapper$Session;->findLayer()Landroid/view/View;

    move-result-object v0

    goto :goto_2

    :cond_6
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    .line 133
    :goto_2
    if-nez v0, :cond_8

    .line 134
    iget-wide v4, p0, Lcom/gramforge/NotInterestedTapper$Session;->started:J

    sub-long/2addr v2, v4

    const-wide/16 v4, 0x9c4

    cmp-long p1, v2, v4

    if-lez p1, :cond_7

    invoke-direct {p0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    .line 135
    :cond_7
    return v1

    .line 137
    :cond_8
    iget-object v6, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    if-nez v6, :cond_9

    move v6, v1

    goto :goto_3

    :cond_9
    move v6, v5

    .line 138
    :goto_3
    if-eqz v6, :cond_c

    .line 139
    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    .line 140
    iput-wide v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->seen:J

    .line 142
    if-nez p1, :cond_b

    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-virtual {v0}, Landroid/view/View;->isLaidOut()Z

    move-result v0

    if-nez v0, :cond_a

    goto :goto_4

    :cond_a
    move v0, v5

    goto :goto_5

    :cond_b
    :goto_4
    move v0, v1

    :goto_5
    iput-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->hiddenBeforeDraw:Z

    .line 144
    :cond_c
    invoke-direct {p0}, Lcom/gramforge/NotInterestedTapper$Session;->conceal()V

    .line 145
    iget-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->clickPending:Z

    if-nez v0, :cond_f

    .line 146
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->clickableRow(Landroid/view/View;)Landroid/view/View;

    move-result-object v0

    .line 147
    if-eqz v0, :cond_d

    .line 148
    iput-boolean v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->clickPending:Z

    .line 150
    iget-object v2, p0, Lcom/gramforge/NotInterestedTapper$Session;->handler:Landroid/os/Handler;

    new-instance v3, Lcom/gramforge/NotInterestedTapper$Session$1;

    invoke-direct {v3, p0, v0}, Lcom/gramforge/NotInterestedTapper$Session$1;-><init>(Lcom/gramforge/NotInterestedTapper$Session;Landroid/view/View;)V

    invoke-virtual {v2, v3}, Landroid/os/Handler;->postAtFrontOfQueue(Ljava/lang/Runnable;)Z

    goto :goto_6

    .line 160
    :cond_d
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->layer:Landroid/view/View;

    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->scroll(Landroid/view/View;)Z

    move-result v0

    if-eqz v0, :cond_e

    .line 161
    iget v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->scrolls:I

    add-int/2addr v0, v1

    iput v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->scrolls:I

    goto :goto_6

    .line 162
    :cond_e
    iget-wide v7, p0, Lcom/gramforge/NotInterestedTapper$Session;->seen:J

    sub-long/2addr v2, v7

    const-wide/16 v7, 0x5dc

    cmp-long v0, v2, v7

    if-lez v0, :cond_f

    .line 163
    const-string p1, "Not interested menu not found"

    invoke-static {v4, p1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    .line 164
    invoke-direct {p0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    .line 165
    return v1

    .line 170
    :cond_f
    :goto_6
    if-eqz p1, :cond_11

    if-nez v6, :cond_10

    goto :goto_7

    :cond_10
    move v1, v5

    :cond_11
    :goto_7
    return v1
.end method

.method private textRow(Landroid/view/View;I)Landroid/view/View;
    .locals 4

    .line 291
    const/4 v0, 0x0

    if-eqz p1, :cond_4

    const/16 v1, 0x28

    if-gt p2, v1, :cond_4

    invoke-virtual {p1}, Landroid/view/View;->getVisibility()I

    move-result v1

    if-nez v1, :cond_4

    iget-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->origin:Landroid/view/View;

    if-ne p1, v1, :cond_0

    goto :goto_1

    .line 292
    :cond_0
    instance-of v1, p1, Landroid/widget/TextView;

    if-eqz v1, :cond_1

    iget-object v1, p0, Lcom/gramforge/NotInterestedTapper$Session;->before:Ljava/util/IdentityHashMap;

    invoke-virtual {v1, p1}, Ljava/util/IdentityHashMap;->containsKey(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :cond_1

    .line 293
    move-object v1, p1

    check-cast v1, Landroid/widget/TextView;

    invoke-virtual {v1}, Landroid/widget/TextView;->getText()Ljava/lang/CharSequence;

    move-result-object v1

    .line 294
    if-eqz v1, :cond_1

    invoke-interface {v1}, Ljava/lang/CharSequence;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v1

    const-string v2, "Not interested"

    invoke-virtual {v2, v1}, Ljava/lang/String;->equalsIgnoreCase(Ljava/lang/String;)Z

    move-result v1

    if-eqz v1, :cond_1

    return-object p1

    .line 296
    :cond_1
    instance-of v1, p1, Landroid/view/ViewGroup;

    if-eqz v1, :cond_3

    .line 297
    check-cast p1, Landroid/view/ViewGroup;

    .line 298
    invoke-virtual {p1}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v1

    add-int/lit8 v1, v1, -0x1

    :goto_0
    if-ltz v1, :cond_3

    .line 299
    invoke-virtual {p1, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v2

    add-int/lit8 v3, p2, 0x1

    invoke-direct {p0, v2, v3}, Lcom/gramforge/NotInterestedTapper$Session;->textRow(Landroid/view/View;I)Landroid/view/View;

    move-result-object v2

    .line 300
    if-eqz v2, :cond_2

    return-object v2

    .line 298
    :cond_2
    add-int/lit8 v1, v1, -0x1

    goto :goto_0

    .line 303
    :cond_3
    return-object v0

    .line 291
    :cond_4
    :goto_1
    return-object v0
.end method


# virtual methods
.method public onPreDraw()Z
    .locals 4

    .line 94
    const/4 v0, 0x1

    :try_start_0
    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->step(Z)Z

    move-result v0
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    return v0

    .line 95
    :catch_0
    move-exception v1

    .line 96
    const-string v2, "GramForge"

    const-string v3, "Not interested menu lookup failed"

    invoke-static {v2, v3, v1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    .line 97
    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    .line 98
    return v0
.end method

.method public run()V
    .locals 3

    .line 103
    iget-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    if-eqz v0, :cond_0

    return-void

    .line 105
    :cond_0
    const/4 v0, 0x0

    :try_start_0
    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->step(Z)Z
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    .line 110
    nop

    .line 111
    iget-boolean v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->done:Z

    if-nez v0, :cond_1

    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->handler:Landroid/os/Handler;

    const-wide/16 v1, 0x10

    invoke-virtual {v0, p0, v1, v2}, Landroid/os/Handler;->postDelayed(Ljava/lang/Runnable;J)Z

    .line 112
    :cond_1
    return-void

    .line 106
    :catch_0
    move-exception v0

    .line 107
    const-string v1, "GramForge"

    const-string v2, "Not interested menu lookup failed"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    .line 108
    const/4 v0, 0x1

    invoke-direct {p0, v0}, Lcom/gramforge/NotInterestedTapper$Session;->finish(Z)V

    .line 109
    return-void
.end method

.method start()V
    .locals 2

    .line 85
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    const/4 v1, 0x0

    invoke-direct {p0, v0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->remember(Landroid/view/View;I)V

    .line 86
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->root:Landroid/view/View;

    invoke-virtual {v0}, Landroid/view/View;->getViewTreeObserver()Landroid/view/ViewTreeObserver;

    move-result-object v0

    iput-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->observer:Landroid/view/ViewTreeObserver;

    .line 87
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->observer:Landroid/view/ViewTreeObserver;

    invoke-virtual {v0, p0}, Landroid/view/ViewTreeObserver;->addOnPreDrawListener(Landroid/view/ViewTreeObserver$OnPreDrawListener;)V

    .line 89
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session;->handler:Landroid/os/Handler;

    invoke-virtual {v0, p0}, Landroid/os/Handler;->post(Ljava/lang/Runnable;)Z

    .line 90
    return-void
.end method
