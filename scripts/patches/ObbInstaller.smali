.class public final Lcom/injustice/preserve/ObbInstaller;
.super Ljava/lang/Object;
.source "ObbInstaller.java"

# Bundled-UE3AndroidOBB installer for the single-APK preservation build.
#
# ensure(ctx, dirPath) copies the two OBB assets bundled in this APK
#   assets/main.5021016.com.wb.goog.injustice.obb   (1,343,313,121 bytes)
#   assets/patch.5021016.com.wb.goog.injustice.obb  (1,343,313,070 bytes)
# into dirPath (the app's external files dir) on first launch, so the engine's
# existing filesystem expansion path works unchanged. Idempotent: files that
# already exist with the exact expected size are skipped. Copy goes to <name>.tmp
# then rename, so an interrupted copy is retried on the next launch.
#
# Register discipline (copyAssetToFile, .locals 8 -> v0..v7 locals, p0..p4 = v8..v12):
#   v0 = dir File, v1 = dst File, v2 = tmp File, v3/v4 = log-message temporaries
#   (never v0..v2), v5 = buffer, v6 = read count / FileDescriptor, v7 = zero.
# Catch handlers only use freshly-defined registers (verifier-safe).


# static fields
.field private static final TAG:Ljava/lang/String; = "InjusticePreserve"

.field private static final MAIN_NAME:Ljava/lang/String; = "main.5021016.com.wb.goog.injustice.obb"

.field private static final MAIN_SIZE:J = 0x501154e1L

.field private static final PATCH_NAME:Ljava/lang/String; = "patch.5021016.com.wb.goog.injustice.obb"

.field private static final PATCH_SIZE:J = 0x501154aeL


# direct methods
.method private static copyAssetToFile(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;J)V
    .locals 8
    .param p0, "ctx"
    .param p1, "dirPath"
    .param p2, "assetName"
    .param p3, "expectedSize"

    :try_start_0
    new-instance v0, Ljava/io/File;

    invoke-direct {v0, p1}, Ljava/io/File;-><init>(Ljava/lang/String;)V

    invoke-virtual {v0}, Ljava/io/File;->exists()Z

    move-result v1

    if-nez v1, :cond_have_dir

    invoke-virtual {v0}, Ljava/io/File;->mkdirs()Z

    move-result v1

    if-nez v1, :cond_have_dir

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "mkdirs failed: "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, p1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    sget-object v4, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v4, v3}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    return-void

    :cond_have_dir
    new-instance v1, Ljava/io/File;

    invoke-direct {v1, v0, p2}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V

    invoke-virtual {v1}, Ljava/io/File;->length()J

    move-result-wide v2

    invoke-static {v2, v3, p3, p4}, Ljava/lang/Long;->compare(JJ)I

    move-result v2

    if-nez v2, :cond_need_copy

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "already installed: "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    sget-object v4, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v4, v3}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    return-void

    :cond_need_copy
    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "extracting bundled OBB: "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    sget-object v4, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v4, v3}, Landroid/util/Log;->i(Ljava/lang/String;Ljava/lang/String;)I

    new-instance v2, Ljava/io/File;

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    invoke-virtual {v3, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    const-string v4, ".tmp"

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    invoke-direct {v2, v0, v3}, Ljava/io/File;-><init>(Ljava/io/File;Ljava/lang/String;)V

    invoke-virtual {p0}, Landroid/content/Context;->getAssets()Landroid/content/res/AssetManager;

    move-result-object v3

    invoke-virtual {v3, p2}, Landroid/content/res/AssetManager;->open(Ljava/lang/String;)Ljava/io/InputStream;

    move-result-object v3

    new-instance v4, Ljava/io/FileOutputStream;

    invoke-direct {v4, v2}, Ljava/io/FileOutputStream;-><init>(Ljava/io/File;)V

    const v5, 0x100000

    new-array v5, v5, [B

    :goto_copy
    invoke-virtual {v3, v5}, Ljava/io/InputStream;->read([B)I

    move-result v6

    const/4 v7, 0x0

    if-lez v6, :goto_copy_end

    invoke-virtual {v4, v5, v7, v6}, Ljava/io/FileOutputStream;->write([BII)V

    goto :goto_copy

    :goto_copy_end
    invoke-virtual {v4}, Ljava/io/FileOutputStream;->flush()V

    invoke-virtual {v4}, Ljava/io/FileOutputStream;->getFD()Ljava/io/FileDescriptor;

    move-result-object v6

    invoke-virtual {v6}, Ljava/io/FileDescriptor;->sync()V

    invoke-virtual {v4}, Ljava/io/FileOutputStream;->close()V

    invoke-virtual {v3}, Ljava/io/InputStream;->close()V

    invoke-virtual {v2, v1}, Ljava/io/File;->renameTo(Ljava/io/File;)Z

    move-result v3

    if-nez v3, :cond_rename_ok

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "rename failed: "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, p2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    sget-object v4, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v4, v3}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    invoke-virtual {v2}, Ljava/io/File;->delete()Z

    :cond_rename_ok
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_all

    return-void

    :catch_all
    move-exception v6

    new-instance v3, Ljava/lang/StringBuilder;

    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V

    const-string v4, "copyAssetToFile failed: "

    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v3, v6}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v3

    sget-object v4, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v4, v3}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method

.method public static ensure(Landroid/content/Context;Ljava/lang/String;)V
    .locals 4
    .param p0, "ctx"
    .param p1, "dirPath"

    :try_start_0
    if-eqz p1, :cond_end

    if-eqz p0, :cond_end

    sget-object v0, Lcom/injustice/preserve/ObbInstaller;->MAIN_NAME:Ljava/lang/String;

    sget-wide v1, Lcom/injustice/preserve/ObbInstaller;->MAIN_SIZE:J

    invoke-static {p0, p1, v0, v1, v2}, Lcom/injustice/preserve/ObbInstaller;->copyAssetToFile(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;J)V

    sget-object v0, Lcom/injustice/preserve/ObbInstaller;->PATCH_NAME:Ljava/lang/String;

    sget-wide v1, Lcom/injustice/preserve/ObbInstaller;->PATCH_SIZE:J

    invoke-static {p0, p1, v0, v1, v2}, Lcom/injustice/preserve/ObbInstaller;->copyAssetToFile(Landroid/content/Context;Ljava/lang/String;Ljava/lang/String;J)V
    :try_end_0
    .catch Ljava/lang/Throwable; {:try_start_0 .. :try_end_0} :catch_ensure

    :cond_end
    return-void

    :catch_ensure
    move-exception v0

    new-instance v1, Ljava/lang/StringBuilder;

    invoke-direct {v1}, Ljava/lang/StringBuilder;-><init>()V

    const-string v2, "ensure failed: "

    invoke-virtual {v1, v2}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;

    invoke-virtual {v1, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/Object;)Ljava/lang/StringBuilder;

    invoke-virtual {v1}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;

    move-result-object v1

    sget-object v2, Lcom/injustice/preserve/ObbInstaller;->TAG:Ljava/lang/String;

    invoke-static {v2, v1}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;)I

    return-void
.end method