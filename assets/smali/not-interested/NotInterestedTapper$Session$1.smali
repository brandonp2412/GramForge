.class Lcom/gramforge/NotInterestedTapper$Session$1;
.super Ljava/lang/Object;
.source "NotInterestedTapper.java"

# interfaces
.implements Ljava/lang/Runnable;


# annotations
.annotation system Ldalvik/annotation/EnclosingMethod;
    value = Lcom/gramforge/NotInterestedTapper$Session;->step(Z)Z
.end annotation

.annotation system Ldalvik/annotation/InnerClass;
    accessFlags = 0x0
    name = null
.end annotation


# instance fields
.field final synthetic this$0:Lcom/gramforge/NotInterestedTapper$Session;

.field final synthetic val$row:Landroid/view/View;


# direct methods
.method constructor <init>(Lcom/gramforge/NotInterestedTapper$Session;Landroid/view/View;)V
    .locals 0
    .annotation system Ldalvik/annotation/MethodParameters;
        accessFlags = {
            0x8010,
            0x1010
        }
        names = {
            null,
            null
        }
    .end annotation

    .annotation system Ldalvik/annotation/Signature;
        value = {
            "()V"
        }
    .end annotation

    .line 150
    iput-object p2, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->val$row:Landroid/view/View;

    iput-object p1, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    invoke-direct {p0}, Ljava/lang/Object;-><init>()V

    return-void
.end method


# virtual methods
.method public run()V
    .locals 6

    .line 152
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    const/4 v1, 0x0

    invoke-static {v0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->access$002(Lcom/gramforge/NotInterestedTapper$Session;Z)Z

    .line 153
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper$Session;->access$100(Lcom/gramforge/NotInterestedTapper$Session;)Z

    move-result v0

    if-nez v0, :cond_2

    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    invoke-static {v0}, Lcom/gramforge/NotInterestedTapper$Session;->access$200(Lcom/gramforge/NotInterestedTapper$Session;)J

    move-result-wide v2

    const-wide/16 v4, 0x0

    cmp-long v0, v2, v4

    if-eqz v0, :cond_0

    goto :goto_0

    .line 154
    :cond_0
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->val$row:Landroid/view/View;

    invoke-virtual {v0}, Landroid/view/View;->isAttachedToWindow()Z

    move-result v0

    if-eqz v0, :cond_1

    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->val$row:Landroid/view/View;

    invoke-virtual {v0}, Landroid/view/View;->performClick()Z

    move-result v0

    if-eqz v0, :cond_1

    .line 155
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    invoke-static {}, Landroid/os/SystemClock;->uptimeMillis()J

    move-result-wide v2

    invoke-static {v0, v2, v3}, Lcom/gramforge/NotInterestedTapper$Session;->access$202(Lcom/gramforge/NotInterestedTapper$Session;J)J

    .line 156
    iget-object v0, p0, Lcom/gramforge/NotInterestedTapper$Session$1;->this$0:Lcom/gramforge/NotInterestedTapper$Session;

    invoke-static {v0, v1}, Lcom/gramforge/NotInterestedTapper$Session;->access$300(Lcom/gramforge/NotInterestedTapper$Session;Z)Z

    .line 158
    :cond_1
    return-void

    .line 153
    :cond_2
    :goto_0
    return-void
.end method
