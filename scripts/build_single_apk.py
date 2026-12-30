#!/usr/bin/env python3
"""
build_single_apk.py — Injustice: Gods Among Us v3.5.1 (agmod Mali MOD) -> single-APK build.

What the source is
------------------
agmod.org "Injustice v3.5-Mali-Mod-apk Data" archive (7z):
  * injustice v3.5-Mali-Mod.agmod.org.apk   (44 MB, UE3 Java app, re-signed MOD, AIWU/25game SDK)
  * com.wb.goog.injustice/main.5021016.com.wb.goog.injustice.obb  (1,343,313,121 B, UE3AndroidOBB)
  * com.wb.goog.injustice/patch.5021016.com.wb.goog.injustice.obb (1,343,313,070 B, UE3AndroidOBB)
The two OBBs are complementary (zero shared file names; main=1952 files, patch=2106 files).

Bugs in the source MOD
----------------------
1. Launch requires the OBBs to be hand-placed in /sdcard/Android/obb/<pkg>/.
2. With any internet connectivity the launch flow (UE3JavaApp.CanDownloadExpansionFiles)
   diverts into the Google Play expansion-downloader path (:cond_5), which cannot work
   on a re-signed APK -> game never launches / crashes. Offline it takes the local-OBB
   path (:cond_3) and works.

Patches applied (all in classes.dex / smali, asserted byte-exact before editing)
--------------------------------------------------------------------------------
A. UE3JavaApp.CheckForExistingExpansionFiles():
   - OBB directory source: Helpers.getSaveFilePath(ctx)  ->  ctx.getExternalFilesDir(null)
     (app-writable on every Android version; no scoped-storage questions, no permissions).
   - Before scanning, call ObbInstaller.ensure(ctx, dir): on first launch the two bundled
     OBB assets (added to this APK, STORED) are copied to the target dir (tmp+rename,
     size-verified, idempotent). Later launches skip the copy.
   - Null-dir guard jumps to a new :cond_nodir label returning false (old behavior).
B. UE3JavaApp.CanDownloadExpansionFiles():
   - Remove "if-nez v4, :cond_5" so the method ALWAYS falls through to :cond_3 (local OBB
     check) even when online -> no Play-download diversion, no online crash.
   - NetWorkChecker probe URL "https://www.google.com" -> "http://127.0.0.1/" so the probe
     fails fast instead of making a real network call (game stays fully offline by design).
C. New class com/injustice/preserve/ObbInstaller (scripts/patches/ObbInstaller.smali).

Everything else in the APK is copied byte-for-byte from the source (entry order,
compression methods, attributes preserved; META-INF dropped; then zipalign + v1/v2/v3).

Build steps
-----------
1. Verify SHA-256 of the source 7z and of the inner MOD APK (recorded in source/SHA256SUMS.txt).
2. Apply smali patches to work/full (idempotent; every edit asserts its original text).
3. apktool b work/full -> work/slim-built.apk; verify rebuilt classes.dex.
4. Splice source APK + new classes.dex + 2 OBB assets (streamed from the 7z) -> work/unsigned.apk.
   All STORED entries get zipalign-style extra-field zero padding (4-byte data alignment)
   because dropping META-INF / swapping the dex shifts every later offset.
5. Sign with uber-apk-signer (--skipZipAlign, TMPDIR on disk; the shared sign-apk.sh
   cannot run here: its built-in zipalign binary needs a missing libc++.so and /tmp is
   tmpfs) -> release/ + .sha256, then signature verification. See sign_release().

NOTE: peak disk use ~5.4 GB (unsigned + signed 2.65 GB APKs coexist during signing).
      First launch on-device copies ~2.6 GB of bundled OBBs once (splash screen visible).
"""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(ROOT)
SEVENZ = os.path.expanduser("~/Downloads/injustice v3.5-Mali-Mod-apk Data.7z")

MEMBER_APK = "injustice v3.5-Mali-Mod.agmod.org.apk"
MEMBER_MAIN = "com.wb.goog.injustice/main.5021016.com.wb.goog.injustice.obb"
MEMBER_PATCH = "com.wb.goog.injustice/patch.5021016.com.wb.goog.injustice.obb"
MAIN_SIZE = 1343313121
PATCH_SIZE = 1343313070

WORK = os.path.join(ROOT, "work")
SRC_APK_DIR = os.path.join(WORK, "src")
FULL = os.path.join(WORK, "full")
UE3_SMALI = os.path.join(FULL, "smali", "com", "epicgames", "virtuos", "UnrealEngine3", "UE3JavaApp.smali")
OBB_INSTALLER_SRC = os.path.join(ROOT, "scripts", "patches", "ObbInstaller.smali")
OBB_INSTALLER_DST = os.path.join(FULL, "smali", "com", "injustice", "preserve", "ObbInstaller.smali")
SLIM_BUILT = os.path.join(WORK, "slim-built.apk")
UNSIGNED = os.path.join(WORK, "InjusticeGAU-v3.5.1-Mali-mod-oneapk-unsigned.apk")
RELEASE_NAME = "InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk"
RELEASE = os.path.join(ROOT, "release", RELEASE_NAME)

EXPECTED_HASHES = {}  # filled from source/SHA256SUMS.txt


def die(msg):
    print(f"FATAL: {msg}", file=sys.stderr)
    sys.exit(1)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_expected_hashes():
    sums = os.path.join(ROOT, "source", "SHA256SUMS.txt")
    if not os.path.exists(sums):
        die(f"{sums} missing")
    with open(sums) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            h, _, name = line.partition("  ")
            EXPECTED_HASHES[name.strip()] = h.strip()


def check_hash(path, expected_name, actual_size=None):
    if expected_name not in EXPECTED_HASHES:
        die(f"no recorded hash for {expected_name}")
    got = sha256_file(path)
    exp = EXPECTED_HASHES[expected_name]
    if got != exp:
        die(f"hash mismatch for {path}\n  expected {exp}\n  got      {got}")
    if actual_size is not None and os.path.getsize(path) != actual_size:
        die(f"size mismatch for {path}")
    print(f"[ok] sha256 verified: {os.path.basename(path)} ({got[:16]}...)")


def run(cmd, **kw):
    print("[cmd]", " ".join(cmd) if isinstance(cmd, list) else cmd)
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        die(f"command failed ({r.returncode}): {cmd}")
    return r


def sevenz_extract(member, outdir):
    os.makedirs(outdir, exist_ok=True)
    run(["7z", "x", "-y", f"-o{outdir}", SEVENZ, member])
    return os.path.join(outdir, os.path.basename(member))


def sevenz_stream(member):
    """Popen 7z x -so -> stdout pipe with the member bytes."""
    return subprocess.Popen(["7z", "x", "-so", SEVENZ, member], stdout=subprocess.PIPE)


# ---------------------------------------------------------------- smali patches
PATCH_A_OLD = """    .line 6990
    invoke-static {p0}, Lcom/google/android/vending/expansion/downloader/Helpers;->getSaveFilePath(Landroid/content/Context;)Ljava/lang/String;

    move-result-object v0

    .line 6994
    new-instance v1, Ljava/io/File;
"""

PATCH_A_NEW = """    .line 6990
    const/4 v0, 0x0

    invoke-virtual {p0, v0}, Lcom/epicgames/virtuos/UnrealEngine3/UE3JavaApp;->getExternalFilesDir(Ljava/lang/String;)Ljava/io/File;

    move-result-object v1

    if-eqz v1, :cond_nodir

    invoke-virtual {v1}, Ljava/io/File;->getAbsolutePath()Ljava/lang/String;

    move-result-object v0

    invoke-static {p0, v0}, Lcom/injustice/preserve/ObbInstaller;->ensure(Landroid/content/Context;Ljava/lang/String;)V

    .line 6994
    new-instance v1, Ljava/io/File;
"""

PATCH_A2_OLD = """    :cond_2
    move v2, v1

    :cond_3
    return v2
.end method

.method private CheckPermissions()Ljava/util/ArrayList;
"""

PATCH_A2_NEW = """    :cond_2
    move v2, v1

    :cond_3
    return v2

    :cond_nodir
    const/4 v2, 0x0

    return v2
.end method

.method private CheckPermissions()Ljava/util/ArrayList;
"""

PATCH_B1_OLD = """    :cond_2
    if-nez v4, :cond_5

    .line 3323
    :cond_3
"""

PATCH_B1_NEW = """    :cond_2
    .line 3323
    :cond_3
"""

PATCH_B2_OLD = 'const-string v7, "https://www.google.com"'
PATCH_B2_NEW = 'const-string v7, "http://127.0.0.1/"'


def apply_edit(path, old, new, applied_marker, label):
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        if applied_marker in text:
            print(f"[ok] patch {label}: already applied")
            return
        die(f"patch {label}: original text found {text.count(old)}x (expected exactly 1) - refusing to guess")
    text = text.replace(old, new)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"[ok] patch {label}: applied")


def patch_smali(src_apk):
    if not os.path.exists(UE3_SMALI):
        # work/full is disposable (272 MB); re-decode from the verified source APK
        print("[cmd] apktool d (re-decode work/full)")
        run([os.path.join(WS, "_shared", "bin", "apktool"), "d", "-f", "-o", FULL, src_apk])
    # A: OBB dir source + bundled-OBB extraction hook
    apply_edit(UE3_SMALI, PATCH_A_OLD, PATCH_A_NEW,
               "Lcom/injustice/preserve/ObbInstaller;->ensure", "A (CheckForExistingExpansionFiles)")
    apply_edit(UE3_SMALI, PATCH_A2_OLD, PATCH_A2_NEW,
               ":cond_nodir", "A2 (:cond_nodir label)")
    # B1: never divert to the Play expansion-download flow
    apply_edit(UE3_SMALI, PATCH_B1_OLD, PATCH_B1_NEW,
               "    :cond_2\n    .line 3323", "B1 (force local-OBB path)")
    # B2: fail-fast network probe, no real google.com call
    apply_edit(UE3_SMALI, PATCH_B2_OLD, PATCH_B2_NEW,
               'const-string v7, "http://127.0.0.1/"', "B2 (probe URL)")
    # C: ObbInstaller class
    if not os.path.exists(OBB_INSTALLER_SRC):
        die(f"{OBB_INSTALLER_SRC} missing")
    os.makedirs(os.path.dirname(OBB_INSTALLER_DST), exist_ok=True)
    shutil.copyfile(OBB_INSTALLER_SRC, OBB_INSTALLER_DST)
    print("[ok] patch C: ObbInstaller.smali installed")


def verify_slim_built():
    with zipfile.ZipFile(SLIM_BUILT) as z:
        names = z.namelist()
        if "classes.dex" not in names:
            die("slim build has no classes.dex")
        dex = z.read("classes.dex")
    if dex[:4] != b"dex\n":
        die("rebuilt classes.dex has bad magic")
    for marker in (b"ObbInstaller", b"getExternalFilesDir", b"127.0.0.1"):
        if marker not in dex:
            die(f"rebuilt classes.dex missing marker {marker!r}")
    print(f"[ok] slim classes.dex verified ({len(dex)} bytes, markers present)")


def copy_zinfo(src_info):
    zi = zipfile.ZipInfo(src_info.filename, date_time=src_info.date_time)
    zi.compress_type = src_info.compress_type
    zi.external_attr = src_info.external_attr
    zi.internal_attr = src_info.internal_attr
    zi.create_system = src_info.create_system
    zi.extra = src_info.extra
    zi.comment = src_info.comment
    return zi


def align_pad(dst_fp, name, extra):
    """Bytes of zero-padding for the local-header extra field so the entry's
    data starts at a 4-byte boundary — exactly what AOSP zipalign does
    (ZipEntry::addPadding lengthens the extra field with zero bytes)."""
    pos = dst_fp.tell() + 30 + len(name) + len(extra)
    return (-(pos)) % 4


def splice(src_apk, new_dex_bytes):
    """source APK + patched classes.dex + bundled OBB assets, minus META-INF.

    Every STORED entry (copied source entries and the new assets) gets its local
    extra field zero-padded so its data offset is 4-byte aligned in the OUTPUT
    apk: dropping META-INF and swapping classes.dex shifts all later offsets, so
    the source's alignment does not survive a naive copy.
    """
    chunk = 1 << 20
    n_aligned = 0
    with zipfile.ZipFile(src_apk) as src, \
         zipfile.ZipFile(UNSIGNED, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as dst:
        n_copied = n_replaced = 0
        for info in src.infolist():
            name = info.filename
            if name.startswith("META-INF/"):
                continue
            zi = copy_zinfo(info)
            if name == "classes.dex":
                with dst.open(zi, "w") as f:
                    f.write(new_dex_bytes)
                n_replaced += 1
                continue
            if zi.compress_type == zipfile.ZIP_STORED and info.file_size > 0:
                pad = align_pad(dst.fp, name, zi.extra)
                if pad:
                    zi.extra = zi.extra + b"\x00" * pad
                    n_aligned += 1
            with src.open(info) as r, dst.open(zi, "w") as w:
                shutil.copyfileobj(r, w, chunk)
            n_copied += 1
        if n_replaced != 1:
            die(f"expected to replace classes.dex once, replaced {n_replaced}")
        # bundled OBB assets, STORED, streamed from the 7z, 4-byte aligned
        for member, arc, size in (
            (MEMBER_MAIN, "assets/" + os.path.basename(MEMBER_MAIN), MAIN_SIZE),
            (MEMBER_PATCH, "assets/" + os.path.basename(MEMBER_PATCH), PATCH_SIZE),
        ):
            zi = zipfile.ZipInfo(arc, date_time=(2024, 3, 14, 15, 48, 28))
            zi.compress_type = zipfile.ZIP_STORED
            zi.external_attr = 0o600 << 16
            zi.create_system = 0
            zi.extra = b"\x00" * align_pad(dst.fp, arc, b"")
            written = 0
            proc = sevenz_stream(member)
            try:
                with dst.open(zi, "w") as w:
                    while True:
                        b = proc.stdout.read(chunk)
                        if not b:
                            break
                        w.write(b)
                        written += len(b)
            finally:
                proc.stdout.close()
                proc.wait()
            if written != size:
                die(f"streamed {written} bytes for {member}, expected {size}")
            print(f"[ok] spliced asset {arc} ({written} bytes, stored, extra pad {len(zi.extra)})")
    print(f"[ok] spliced: {n_copied} entries copied ({n_aligned} re-aligned), "
          f"classes.dex replaced, 2 assets added")


def verify_unsigned(src_apk):
    with zipfile.ZipFile(src_apk) as s, zipfile.ZipFile(UNSIGNED) as u:
        s_names = {n for n in s.namelist() if not n.startswith("META-INF/")}
        u_names = set(u.namelist())
        expected = s_names | {"assets/" + os.path.basename(MEMBER_MAIN),
                              "assets/" + os.path.basename(MEMBER_PATCH)}
        if u_names != expected:
            die(f"entry set mismatch: missing {expected - u_names}, extra {u_names - expected}")
        for n in ("assets/" + os.path.basename(MEMBER_MAIN),
                  "assets/" + os.path.basename(MEMBER_PATCH)):
            info = u.getinfo(n)
            if info.compress_type != zipfile.ZIP_STORED:
                die(f"{n} not stored")
        # spot-check: first 13 bytes of each OBB asset must be the UE3AndroidOBB magic
        for n in ("assets/" + os.path.basename(MEMBER_MAIN),
                  "assets/" + os.path.basename(MEMBER_PATCH)):
            with u.open(n) as f:
                if f.read(13) != b"UE3AndroidOBB":
                    die(f"{n} bad magic")
        # classes.dex must differ from source (it is patched) and be valid dex
        sd = s.read("classes.dex")
        ud = u.read("classes.dex")
        if sd == ud:
            die("classes.dex unchanged - patch did not make it into the splice")
        if ud[:4] != b"dex\n":
            die("spliced classes.dex bad magic")
        # every STORED entry's data must be 4-byte aligned (zipalign equivalence)
        import struct
        misaligned = 0
        with open(UNSIGNED, "rb") as fh:
            for i in u.infolist():
                if i.compress_type != zipfile.ZIP_STORED or i.file_size == 0:
                    continue
                fh.seek(i.header_offset)
                lh = fh.read(30)
                fnl, exl = struct.unpack("<HH", lh[26:30])
                if (i.header_offset + 30 + fnl + exl) % 4 != 0:
                    misaligned += 1
                    print(f"  misaligned: {i.filename}")
        if misaligned:
            die(f"{misaligned} stored entries not 4-byte aligned")
    print(f"[ok] unsigned APK verified: {len(u_names)} entries, assets stored + magic ok, "
          f"all stored entries 4-byte aligned, dex patched")


def sign_release():
    """Sign the (already zipalign-equivalent) unsigned APK with uber-apk-signer.

    Deviation from _shared/scripts/sign-apk.sh, forced by this host:
      * the signer's built-in zipalign binary cannot execute here (missing
        libc++.so) and /tmp is tmpfs (RAM-backed) so its 2.6 GB align temp would
        exhaust memory; alignment is therefore done in splice() instead
        (AOSP-zipalign-style zero padding of the local extra field, verified
        afterwards for every stored entry), and
      * the signer runs with --skipZipAlign and TMPDIR on disk.
    Same tool, same embedded debug keystore (cert SHA-256
    1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953),
    v1/v2/v3, plus the .sha256 sidecar sign-apk.sh would write.
    """
    import glob
    jars = glob.glob(os.path.join(WS, "_shared", "tools", "uber-apk-signer*.jar"))
    if not jars:
        die("uber-apk-signer jar not found")
    uber = jars[0]
    rel_dir = os.path.dirname(RELEASE)
    os.makedirs(rel_dir, exist_ok=True)
    # Space-free, on-disk (not tmpfs) temp dir: JAVA_TOOL_OPTIONS cannot carry the
    # space in ".../Default Project/...", and /tmp is RAM-backed here.
    signtmp = "/var/tmp/injustice-signtmp"
    os.makedirs(signtmp, exist_ok=True)
    env = dict(os.environ, TMPDIR=signtmp)

    before = set(os.listdir(rel_dir))
    run(["java", "-jar", uber, "-a", UNSIGNED, "--skipZipAlign", "--allowResign",
         "-o", rel_dir], env=env)
    produced = [f for f in os.listdir(rel_dir)
                if f.endswith(".apk") and f not in before]
    if len(produced) != 1:
        die(f"signer produced {len(produced)} apks in {rel_dir}: {produced}")
    src = os.path.join(rel_dir, produced[0])
    if os.path.exists(RELEASE):
        os.remove(RELEASE)
    os.replace(src, RELEASE)
    digest = sha256_file(RELEASE)
    with open(RELEASE + ".sha256", "w") as f:
        f.write(f"{digest}  {RELEASE_NAME}\n")
    print(f"[ok] signed -> {RELEASE}")
    print(f"[ok] sha256: {digest}")

    # verify signature against the workspace-standard debug cert
    # (alignment already verified in verify_unsigned)
    run(["java", "-jar", uber, "-a", RELEASE, "--skipZipAlign", "-y", "--verbose",
         "--verifySha256",
         "1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953"],
        env=env)
    shutil.rmtree(signtmp, ignore_errors=True)


def main():
    load_expected_hashes()
    sign_only = "--sign-only" in sys.argv

    # 1. source verification
    if not os.path.exists(SEVENZ):
        die(f"source archive not found: {SEVENZ}")
    check_hash(SEVENZ, os.path.basename(SEVENZ))

    src_apk = sevenz_extract(MEMBER_APK, SRC_APK_DIR)
    check_hash(src_apk, MEMBER_APK, actual_size=44461003)

    if sign_only:
        if not os.path.exists(UNSIGNED):
            die("--sign-only but unsigned APK missing")
        sign_release()
        print(f"\nDONE: {RELEASE}")
        return

    # 2-3. patch + slim rebuild
    patch_smali(src_apk)
    run([os.path.join(WS, "_shared", "bin", "apktool"), "b", FULL, "-o", SLIM_BUILT])
    verify_slim_built()

    # 4. splice
    if os.path.exists(UNSIGNED):
        os.remove(UNSIGNED)
    with zipfile.ZipFile(SLIM_BUILT) as z:
        new_dex = z.read("classes.dex")
    splice(src_apk, new_dex)
    verify_unsigned(src_apk)

    # 5. sign + verify
    sign_release()
    print(f"\nDONE: {RELEASE}")


if __name__ == "__main__":
    main()