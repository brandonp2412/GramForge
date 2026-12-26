.class public final Lcom/gramforge/DirectRequestsHeaderFilter;
.super Ljava/lang/Object;
.implements Landroid/view/ViewTreeObserver$OnGlobalLayoutListener;

.field private static final installed:Ljava/util/WeakHashMap;

.field private final inbox:Landroid/view/View;

.method static constructor <clinit>()V
    .locals 1
    new-instance v0, Ljava/util/WeakHashMap;
    invoke-direct {v0}, Ljava/util/WeakHashMap;-><init>()V
    sput-object v0, Lcom/gramforge/DirectRequestsHeaderFilter;->installed:Ljava/util/WeakHashMap;
    return-void
.end method

.method private constructor <init>(Landroid/view/View;)V
    .locals 0

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    iput-object p1, p0, Lcom/gramforge/DirectRequestsHeaderFilter;->inbox:Landroid/view/View;

    return-void
.end method

.method public static install(Landroid/view/View;)V
    .locals 3

    move-object v0, p0

    if-eqz v0, :done
    sget-object v2, Lcom/gramforge/DirectRequestsHeaderFilter;->installed:Ljava/util/WeakHashMap;
    invoke-virtual {v2, v0}, Ljava/util/WeakHashMap;->containsKey(Ljava/lang/Object;)Z
    move-result v1
    if-nez v1, :done
    sget-object v1, Ljava/lang/Boolean;->TRUE:Ljava/lang/Boolean;
    invoke-virtual {v2, v0, v1}, Ljava/util/WeakHashMap;->put(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;

    new-instance v1, Lcom/gramforge/DirectRequestsHeaderFilter;

    invoke-direct {v1, v0}, Lcom/gramforge/DirectRequestsHeaderFilter;-><init>(Landroid/view/View;)V

    invoke-virtual {v0}, Landroid/view/View;->getViewTreeObserver()Landroid/view/ViewTreeObserver;

    move-result-object v2

    invoke-virtual {v2, v1}, Landroid/view/ViewTreeObserver;->addOnGlobalLayoutListener(Landroid/view/ViewTreeObserver$OnGlobalLayoutListener;)V

    invoke-static {v0}, Lcom/gramforge/DirectRequestsHeaderFilter;->hide(Landroid/view/View;)V

    :done
    return-void
.end method

.method public onGlobalLayout()V
    .locals 1

    iget-object v0, p0, Lcom/gramforge/DirectRequestsHeaderFilter;->inbox:Landroid/view/View;

    invoke-static {v0}, Lcom/gramforge/DirectRequestsHeaderFilter;->hide(Landroid/view/View;)V

    return-void
.end method

.method public static hide(Landroid/view/View;)V
    .locals 4

    if-eqz p0, :done

    instance-of v0, p0, Landroid/widget/TextView;

    if-eqz v0, :container

    move-object v0, p0

    check-cast v0, Landroid/widget/TextView;

    invoke-virtual {v0}, Landroid/widget/TextView;->getText()Ljava/lang/CharSequence;

    move-result-object v1

    const-string v2, "Turn on notifications"

    invoke-static {v1, v2}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z
    move-result v2
    if-eqz v2, :check_nudge_description
    invoke-virtual {p0}, Landroid/view/View;->getParent()Landroid/view/ViewParent;
    move-result-object v0
    instance-of v2, v0, Landroid/view/View;
    if-eqz v2, :done
    check-cast v0, Landroid/view/View;
    const/16 v2, 0x8
    invoke-virtual {v0, v2}, Landroid/view/View;->setVisibility(I)V
    return-void

    :check_nudge_description
    const-string v2, "Turn on notifications so you don't miss new messages."

    invoke-static {v1, v2}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z
    move-result v2
    if-nez v2, :hide_prompt_text
    const-string v2, "Requests"

    invoke-static {v1, v2}, Landroid/text/TextUtils;->equals(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Z

    move-result v1

    if-eqz v1, :done

    :hide_prompt_text
    const/16 v1, 0x8

    invoke-virtual {p0, v1}, Landroid/view/View;->setVisibility(I)V

    return-void

    :container
    instance-of v0, p0, Landroid/view/ViewGroup;

    if-eqz v0, :done

    move-object v0, p0

    check-cast v0, Landroid/view/ViewGroup;

    invoke-virtual {v0}, Landroid/view/ViewGroup;->getChildCount()I

    move-result v1

    const/4 v2, 0x0

    :loop
    if-ge v2, v1, :done

    invoke-virtual {v0, v2}, Landroid/view/ViewGroup;->getChildAt(I)Landroid/view/View;

    move-result-object v3

    invoke-static {v3}, Lcom/gramforge/DirectRequestsHeaderFilter;->hide(Landroid/view/View;)V

    add-int/lit8 v2, v2, 0x1

    goto :loop

    :done
    return-void
.end method
