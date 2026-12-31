.class public final Lcom/gramforge/NotInterestedTapper;
.super Ljava/lang/Object;
.source "NotInterestedTapper.java"


# annotations
.annotation system Ldalvik/annotation/MemberClasses;
    value = {
        Lcom/gramforge/NotInterestedTapper$Session;
    }
.end annotation


# static fields
.field private static final FIND_MS:J = 0x5dcL

.field private static final LEAVE_MS:J = 0x4b0L

.field private static final OPEN_MS:J = 0x9c4L

.field private static final TAG:Ljava/lang/String; = "GramForge"

.field private static final TARGET:Ljava/lang/String; = "Not interested"


# direct methods
.method private constructor <init>()V
    .locals 0

    .line 43
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method

.method static synthetic access$400(Landroid/view/View;Landroid/view/View;)Z
    .locals 0

    .line 33
    invoke-static {p0, p1}, Lcom/gramforge/NotInterestedTapper;->contains(Landroid/view/View;Landroid/view/View;)Z

    move-result p0

    return p0
.end method

.method static synthetic access$500(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;
    .locals 0

    .line 33
    invoke-static {p0, p1}, Lcom/gramforge/NotInterestedTapper;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    return-object p0
.end method

.method static synthetic access$600(Ljava/lang/Object;I)Landroid/app/Dialog;
    .locals 0

    .line 33
    invoke-static {p0, p1}, Lcom/gramforge/NotInterestedTapper;->dialog(Ljava/lang/Object;I)Landroid/app/Dialog;

    move-result-object p0

    return-object p0
.end method

.method private static activityOf(Landroid/content/Context;)Landroid/app/Activity;
    .locals 2

    .line 359
    const/4 v0, 0x0

    :goto_0
    const/16 v1, 0xc

    if-ge v0, v1, :cond_3

    if-eqz p0, :cond_3

    .line 360
    instance-of v1, p0, Landroid/app/Activity;

    if-eqz v1, :cond_0

    check-cast p0, Landroid/app/Activity;

    return-object p0

    .line 361
    :cond_0
    instance-of v1, p0, Landroid/content/ContextWrapper;

    if-nez v1, :cond_1

    goto :goto_1

    .line 362
    :cond_1
    move-object v1, p0

    check-cast v1, Landroid/content/ContextWrapper;

    invoke-virtual {v1}, Landroid/content/ContextWrapper;->getBaseContext()Landroid/content/Context;

    move-result-object v1

    .line 363
    if-ne v1, p0, :cond_2

    goto :goto_1

    .line 364
    :cond_2
    nop

    .line 359
    add-int/lit8 v0, v0, 0x1

    move-object p0, v1

    goto :goto_0

    .line 366
    :cond_3
    :goto_1
    const/4 p0, 0x0

    return-object p0
.end method

.method private static call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;
    .locals 4

    .line 370
    const/4 v0, 0x0

    if-nez p0, :cond_0

    return-object v0

    .line 372
    :cond_0
    :try_start_0
    invoke-virtual {p0}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    move-result-object v1

    const/4 v2, 0x0

    new-array v3, v2, [Ljava/lang/Class;

    invoke-virtual {v1, p1, v3}, Ljava/lang/Class;->getMethod(Ljava/lang/String;[Ljava/lang/Class;)Ljava/lang/reflect/Method;

    move-result-object p1

    .line 373
    new-array v1, v2, [Ljava/lang/Object;

    invoke-virtual {p1, p0, v1}, Ljava/lang/reflect/Method;->invoke(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;

    move-result-object p0
    :try_end_0
    .catch Ljava/lang/ReflectiveOperationException; {:try_start_0 .. :try_end_0} :catch_1
    .catch Ljava/lang/SecurityException; {:try_start_0 .. :try_end_0} :catch_0

    return-object p0

    .line 374
    :catch_0
    move-exception p0

    goto :goto_0

    :catch_1
    move-exception p0

    .line 375
    :goto_0
    return-object v0
.end method

.method private static contains(Landroid/view/View;Landroid/view/View;)Z
    .locals 2

    .line 319
    const/4 v0, 0x0

    if-nez p1, :cond_0

    return v0

    .line 320
    :cond_0
    nop

    :goto_0
    if-eqz p1, :cond_3

    .line 321
    if-ne p1, p0, :cond_1

    const/4 p0, 0x1

    return p0

    .line 322
    :cond_1
    invoke-virtual {p1}, Landroid/view/View;->getParent()Landroid/view/ViewParent;

    move-result-object p1

    .line 323
    instance-of v1, p1, Landroid/view/View;

    if-eqz v1, :cond_2

    check-cast p1, Landroid/view/View;

    goto :goto_1

    :cond_2
    const/4 p1, 0x0

    .line 324
    :goto_1
    goto :goto_0

    .line 325
    :cond_3
    return v0
.end method

.method private static dialog(Ljava/lang/Object;I)Landroid/app/Dialog;
    .locals 5

    .line 329
    const/4 v0, 0x4

    const/4 v1, 0x0

    if-le p1, v0, :cond_0

    return-object v1

    .line 330
    :cond_0
    const-string v0, "getFragments"

    invoke-static {p0, v0}, Lcom/gramforge/NotInterestedTapper;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object p0

    .line 331
    instance-of v0, p0, Ljava/util/List;

    if-nez v0, :cond_1

    return-object v1

    .line 332
    :cond_1
    check-cast p0, Ljava/util/List;

    invoke-interface {p0}, Ljava/util/List;->iterator()Ljava/util/Iterator;

    move-result-object p0

    :goto_0
    invoke-interface {p0}, Ljava/util/Iterator;->hasNext()Z

    move-result v0

    if-eqz v0, :cond_5

    invoke-interface {p0}, Ljava/util/Iterator;->next()Ljava/lang/Object;

    move-result-object v0

    .line 333
    if-nez v0, :cond_2

    goto :goto_0

    .line 334
    :cond_2
    const-string v2, "getDialog"

    invoke-static {v0, v2}, Lcom/gramforge/NotInterestedTapper;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v2

    .line 335
    instance-of v3, v2, Landroid/app/Dialog;

    if-eqz v3, :cond_3

    check-cast v2, Landroid/app/Dialog;

    invoke-virtual {v2}, Landroid/app/Dialog;->isShowing()Z

    move-result v3

    if-eqz v3, :cond_3

    .line 336
    invoke-virtual {v2}, Landroid/app/Dialog;->getWindow()Landroid/view/Window;

    move-result-object v3

    .line 337
    if-eqz v3, :cond_3

    invoke-virtual {v3}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v3

    const/4 v4, 0x0

    invoke-static {v3, v4}, Lcom/gramforge/NotInterestedTapper;->hasTarget(Landroid/view/View;I)Z

    move-result v3

    if-eqz v3, :cond_3

    return-object v2

    .line 339
    :cond_3
    const-string v2, "getChildFragmentManager"

    invoke-static {v0, v2}, Lcom/gramforge/NotInterestedTapper;->call(Ljava/lang/Object;Ljava/lang/String;)Ljava/lang/Object;

    move-result-object v0

    add-int/lit8 v2, p1, 0x1

    invoke-static {v0, v2}, Lcom/gramforge/NotInterestedTapper;->dialog(Ljava/lang/Object;I)Landroid/app/Dialog;

    move-result-object v0

    .line 340
    if-eqz v0, :cond_4

    return-object v0

    .line 341
    :cond_4
    goto :goto_0

    .line 342
    :cond_5
    return-object v1
.end method

.method private static hasTarget(Landroid/view/View;I)Z
    .locals 5

    .line 346
    const/4 v0, 0x0

    if-eqz p0, :cond_4

    const/16 v1, 0x28

    if-le p1, v1, :cond_0

    goto :goto_1

    .line 347
    :cond_0
    instance-of v1, p0, Landroid/widget/TextView;

    const/4 v2, 0x1

    if-eqz v1, :cond_1

    .line 348
    move-object v1, p0

    check-cast v1, Landroid/widget/TextView;

    invoke-virtual {v1}, Landroid/widget/TextView;->getText()Ljava/lang/CharSequence;

    move-result-object v1

    .line 349
    if-eqz v1, :cond_1

    invoke-interface {v1}, Ljava/lang/CharSequence;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-virtual {v1}, Ljava/lang/String;->trim()Ljava/lang/String;

    move-result-object v1

    const-string v3, "Not interested"

    invoke-virtual {v3, v1}, Ljava/lang/String;->equalsIgnoreCase(Ljava/lang/String;)Z

    move-result v1

    if-eqz v1, :cond_1

    return v2

    .line 351
    :cond_1
    instance-of v1, p0, Landroid/view/ViewGroup;

    if-eqz v1, :cond_3

    .line 352
    check-cast p0, Landroid/view/ViewGroup;

    .line 353
    move v1, v0

    :goto_0
    invoke-virtual {p0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v3

    if-ge v1, v3, :cond_3

    invoke-virtual {p0, v1}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v3

    add-int/lit8 v4, p1, 0x1

    invoke-static {v3, v4}, Lcom/gramforge/NotInterestedTapper;->hasTarget(Landroid/view/View;I)Z

    move-result v3

    if-eqz v3, :cond_2

    return v2

    :cond_2
    add-int/lit8 v1, v1, 0x1

    goto :goto_0

    .line 355
    :cond_3
    return v0

    .line 346
    :cond_4
    :goto_1
    return v0
.end method

.method public static schedule(Landroid/view/View;)V
    .locals 3

    .line 46
    if-nez p0, :cond_0

    return-void

    .line 48
    :cond_0
    :try_start_0
    invoke-virtual {p0}, Landroid/view/View;->getContext()Landroid/content/Context;

    move-result-object v0

    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper;->activityOf(Landroid/content/Context;)Landroid/app/Activity;

    move-result-object v0

    .line 49
    if-nez v0, :cond_1

    const/4 v1, 0x0

    goto :goto_0

    :cond_1
    invoke-virtual {v0}, Landroid/app/Activity;->getWindow()Landroid/view/Window;

    move-result-object v1

    .line 50
    :goto_0
    if-eqz v1, :cond_2

    invoke-virtual {v1}, Landroid/view/Window;->getDecorView()Landroid/view/View;

    move-result-object v1

    goto :goto_1

    :cond_2
    invoke-virtual {p0}, Landroid/view/View;->getRootView()Landroid/view/View;

    move-result-object v1

    .line 51
    :goto_1
    if-nez v1, :cond_3

    return-void

    .line 52
    :cond_3
    new-instance v2, Lcom/gramforge/NotInterestedTapper$Session;

    invoke-direct {v2, v0, v1, p0}, Lcom/gramforge/NotInterestedTapper$Session;-><init>(Landroid/app/Activity;Landroid/view/View;Landroid/view/View;)V

    invoke-virtual {v2}, Lcom/gramforge/NotInterestedTapper$Session;->start()V
    :try_end_0
    .catch Ljava/lang/RuntimeException; {:try_start_0 .. :try_end_0} :catch_0

    .line 55
    goto :goto_2

    .line 53
    :catch_0
    move-exception p0

    .line 54
    const-string v0, "GramForge"

    const-string v1, "Not interested could not start"

    invoke-static {v0, v1, p0}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    .line 56
    :goto_2
    return-void
.end method
