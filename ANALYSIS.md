# Injustice: Gods Among Us v3.5.1 (agmod Mali MOD) — single-APK + offline-launch build

## Source and artifacts

- Archive page: https://agmod.org/injustice-gods-among-us-v3-5-mod-apk-data-all-android/
- Source archive (kept at `~/Downloads/injustice v3.5-Mali-Mod-apk Data.7z`, **not** copied
  into `source/` — host has <8 GB free; hashes recorded and verified by the build script):
  - `injustice v3.5-Mali-Mod-apk Data.7z` — 2,575,275,750 bytes,
    SHA-256 `5051e5161b51144345f371ce97f8793a3d399f18346e6d5662a261da03f80a26`
  - members:
    - `injustice v3.5-Mali-Mod.agmod.org.apk` — 44,461,003 bytes,
      SHA-256 `0a56cbfaf2e163eb855e6cb3cd3df4791a0f0506ab0b33d44eb1558a10018725`
    - `com.wb.goog.injustice/main.5021016.com.wb.goog.injustice.obb` — 1,343,313,121 bytes
    - `com.wb.goog.injustice/patch.5021016.com.wb.goog.injustice.obb` — 1,343,313,070 bytes
- This build (`release/`):
  - `InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk` — 2,732,051,456 bytes (2605.61 MiB),
    SHA-256 `c49795526bce7c2ec7df7a2db33d6bd7c3330abbd9dd90ffaecb21a66268a40b`
  - `InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk.sha256` (+ uber `.idsig`)
- Reproducible build: `scripts/build_single_apk.py` + `scripts/patches/ObbInstaller.smali`
  (`--sign-only` re-runs signing from an existing verified unsigned APK; the unsigned
  intermediate is disposable — a full run re-derives it, re-decoding `work/full`
  automatically if needed)

Device status: **no device attached — verified statically only** (hashes, zip structure,
entry diff, dex markers, signature verification). Not tested on hardware.

## APK profile

- Package: `com.wb.goog.injustice`
- versionName `3.5`, versionCode `5013016` (OBB data is version `5021016` = v3.5.1;
  harmless — the launcher scans the OBB dir by `main.*`/`patch.*` prefix, not by version)
- minSdk 23, targetSdk 31; `extractNativeLibs=true`, `requestLegacyExternalStorage=true`,
  `usesCleartextTraffic=true`, `largeHeap=true`
- Engine: **Unreal Engine 3** (Virtuos port) — `UE3JavaApp` Java front-end +
  `lib/armeabi-v7a/libInjusticeGAU.so` (42 MB, ARM32 only — **32-bit ABI required**)
- Launcher chain: `com.aiwu.agree.AiwuAgreementActivity` (AIWU/25game MOD-SDK consent,
  shown once) → `com.aiwu.splash.AiWuSplashActivity` → `UE3JavaApp`
- SDKs bundled: Facebook Audience Network (`assets/audience_network.dex`), Google Play
  services/ads/billing, IronSource, Tapjoy, Swrve, Airship, Adjust, Amazon (API keys in
  `assets/api_key*.txt`), AIWU/25game MOD SDK (`assets/25game/`, `assets.dex`)
- Signature of source MOD: `META-INF/ANDORID.SF` (note the typo — agmod's own signer)
- Data: two **UE3AndroidOBB** containers (custom format, not zip):
  - magic `UE3AndroidOBB` (13 bytes) + entry count u32 @13 + per-entry
    `[pathLen u32 (incl NUL)][path ascii, e.g. ..\UDKGame\CookedAndroid\Textures_ETC.tfc]
    [dataOffset u64][timestamp u32]`; file size = next offset − offset (last: EOF).
    Offsets monotonic; first data offset 0x23a75 (right after the table).
  - main: 1952 files, patch: 2106 files, **zero name overlap** (complementary halves —
    both are required; the engine mounts main+patch as one virtual FS)
  - the string `UE3AndroidOBB` does **not** occur in libInjusticeGAU.so — the engine
    parses the table without magic-checking (or via code we did not locate)

## Why the stock MOD build misbehaves

Two issues, both in `UE3JavaApp` (Virtuos UE3 template):

1. **Hand-place-the-OBB requirement.** `CheckForExistingExpansionFiles()` only scans
   `Helpers.getSaveFilePath(ctx)` (= `/sdcard/Android/obb/<pkg>/`) for `main.*.obb` /
   `patch.*.obb`. No files there → "expansion files missing" dialog, game never starts.
2. **Online-launch crash.** `CanDownloadExpansionFiles()` (called from `onCreate`,
   result XORed into `bLaunchApplication`):
   - probes `https://www.google.com` (4 s timeout) + wifi/mobile state;
   - **online** → `:cond_5`: `DownloaderClientMarshaller.startDownloadServiceIfRequired`
     + `downloaderClientStub.connect()` — the Google Play expansion-download flow. On a
     re-signed MOD APK Play cannot validate ownership → download UI/hang/crash; game
     never launches. This is the "turn off your internet or it crashes" bug (the agmod
     notes tell users to disable Wi-Fi every session).
   - **offline** → `:cond_3`: local OBB scan → found → `bLaunchApplication = true` →
     game runs. Known-good state.
   - `kindlefire` flag: package `com.wb.amzn.injustice` → 1 (Amazon variant embeds the
     OBBs **inside the APK** as `assets/main.1.InjusticeGAU.obb.png`, checked in
     `onCreate`, read natively via `AAssetManager` — `CallJava_IsExpansionInAPK`,
     `getAAsset`, `CallJava_Get{Main,Patch}APKExpansionName` are JNI dispatch-table
     entries in `.data.rel.ro`). Google variant (`kindlefire=0`) never uses this path.

## Changes vs. the source MOD APK

Only `classes.dex` is replaced; two asset entries are added; every other entry is
byte-identical content (order + compression preserved, stored stays stored).
`META-INF/*` dropped.

**Alignment**: dropping META-INF and swapping the dex shifts every later offset, so
the source's 4-byte alignment (368/368 stored entries aligned) does not survive a
naive copy. The splice re-applies zipalign-equivalent alignment: each stored entry's
local-header extra field is lengthened with zero bytes (AOSP `ZipEntry::addPadding`
style — no special extra-field ID) so its data starts 4-byte aligned in the output;
278 entries needed padding, including both new OBB assets (pads 2 and 3). Verified
post-splice: every stored entry's `header_offset + 30 + fnl + exl ≡ 0 (mod 4)`.

**Signing**: uber-apk-signer 1.3.0, embedded debug keystore (cert SHA-256
`1e08a903aef9c3a721510b64ec764d01d3d094eb954161b62544ea8f187b5953`), v1/v2/v3,
run with `--skipZipAlign` and `TMPDIR=/var/tmp/injustice-signtmp` (on-disk,
space-free path). Deviation from `_shared/scripts/sign-apk.sh` forced by this host:
the signer's built-in zipalign binary cannot execute (missing `libc++.so`, no root
to install it) and `/tmp` is tmpfs, so the script's align temp (2.6 GB) would exhaust
RAM; alignment is therefore done in-splice (above) and verified independently. The
`.sha256` sidecar and post-sign `uber -y` verification match sign-apk.sh behavior.
`--sign-only` mode re-runs just the signing step from an existing verified unsigned.

### 1. Manifest

Unchanged (no manifest patch needed — targetSdk 31 stays; `adb install
--bypass-low-target-sdk-block` NOT required since targetSdk ≥ 24).

### 2. Dex (`classes.dex` only)

a) `UE3JavaApp.CheckForExistingExpansionFiles()`:
   - directory source `Helpers.getSaveFilePath(ctx)` → `ctx.getExternalFilesDir(null)`
     (`/storage/emulated/0/Android/data/<pkg>/files/` — app-writable on every Android
     version, no permissions, immune to Android 11+ scoped-storage questions about
     `Android/obb/`);
   - new call `com.injustice.preserve.ObbInstaller.ensure(ctx, dir)` **before** the
     scan: first launch copies the two bundled OBB assets to the dir (tmp+rename,
     size-verified, idempotent); later launches skip instantly;
   - null-dir guard → new `:cond_nodir` label returns false (old behavior preserved).

b) `UE3JavaApp.CanDownloadExpansionFiles()`:
   - removed `if-nez v4, :cond_5` so the method **always** falls through to `:cond_3`
     (local-OBB check) even when online → Play download flow unreachable → the
     online-launch crash is gone;
   - probe URL `https://www.google.com` → `http://127.0.0.1/` (fails fast, no real
     network call; the game is fully offline by MOD design anyway).

c) New class `com/injustice/preserve/ObbInstaller` (source:
   `scripts/patches/ObbInstaller.smali`): `ensure(Context, String)` + private
   `copyAssetToFile(...)`. Copy = 1 MB buffered stream → `<name>.tmp` → fd sync →
   rename; expected sizes hard-asserted (1,343,313,121 / 1,343,313,070); every path
   wrapped in catch-Throwable + log (a failed extract degrades to the original
   "missing OBB" dialog instead of crashing). Register discipline kept verifier-safe
   (log blocks only touch v3/v4; catch handlers only freshly-defined registers).

### 3. Assets (added entries, STORED)

- `assets/main.5021016.com.wb.goog.injustice.obb` (1,343,313,121 B)
- `assets/patch.5021016.com.wb.goog.injustice.obb` (1,343,313,070 B)

Byte-identical streams from the source 7z (verified by size + magic + the build's
stream counters). STORED because the UE3 payload is incompressible (7z LZMA2 only
gained 4%) and deflate would burn first-launch CPU for nothing.

### 4. Native libraries

Unchanged. `libInjusticeGAU.so` untouched (ARM32; no TEXTREL issues surfaced; no
A16 allocator patch needed — that's a Unity-2017-and-earlier arm64 bug, not applicable).

## First-launch behavior (important for users)

On the **first** launch after install, `ObbInstaller` copies ~2.6 GB from the APK into
`Android/data/com.wb.goog.injustice/files/` while the splash screen is up. On typical
eMMC/UFS phones that's ~10–60 s — **don't tap during it** (input during a blocked
onCreate can raise an ANR dialog). Progress is logged: `adb logcat -s InjusticePreserve`.
Storage needed: ~2.65 GB (APK) + ~2.6 GB (extracted data) ≈ **5.3 GB free**.
"Clear data"/uninstall removes the extracted copies; next launch re-extracts
(self-healing). Subsequent launches start immediately.

## Verification performed (static)

- Source 7z + inner APK SHA-256 asserted by the build script before any patching.
- Every smali edit asserted its exact original text (single occurrence) before
  replacement; re-runs are idempotent.
- Rebuilt `classes.dex`: valid `dex\n` magic, contains `ObbInstaller`,
  `getExternalFilesDir`, `127.0.0.1` markers.
- Spliced APK: entry set = source entries − `META-INF/*` + 2 assets; assets STORED with
  correct sizes and `UE3AndroidOBB` magic; `classes.dex` differs from source and is
  valid dex; all other entries streamed with original ZipInfo (order/compression/attrs).
- Final APK: zipalign + v1/v2/v3 signature verified with `uber-apk-signer -a -y`.
- **Not verified**: on-device behavior (no hardware attached here). Runtime risks that
  static checks cannot exclude: (a) engine accepting the OBB path outside
  `Android/obb/` (it only receives the string from
  `JavaCallback_Get{Main,Patch}APKExpansionName` and fopen()s it — high confidence,
  untested); (b) post-launch online SDK behavior (Play Games/FB/etc. may still misbehave
  with internet on — the MOD's own notes claim offline-only play; if crashes persist
  *during gameplay* with Wi-Fi on, next step is SDK neutering or dropping the INTERNET
  permission after auditing SDK exception paths).

## Failure signatures → next actions

- Splash hangs forever, logcat has no `InjusticePreserve` lines → dex patch didn't load;
  re-check `classes.dex` splice.
- `InjusticePreserve: copyAssetToFile failed: ... no space left` → free ~3 GB on device.
- "expansion files missing" dialog after first launch → check
  `adb shell ls /sdcard/Android/data/com.wb.goog.injustice/files/` for the two OBBs;
  if absent, logcat will show the ObbInstaller error.
- Game launches but crashes at WB logo with internet on → L2 SDK issue (see above).
- Crash `VerifyError`/`ClassNotFoundException com.injustice.preserve.ObbInstaller` →
  smali verifier issue; disassemble built dex (`jadx`/`baksmali`) and compare against
  `scripts/patches/ObbInstaller.smali`.

---

Injustice: Gods Among Us © Warner Bros. Interactive Entertainment / NetherRealm Studios.
Unofficial preservation build only — no game code or assets are claimed as ours; this
project exists to keep a delisted/modded mobile title runnable on modern Android.