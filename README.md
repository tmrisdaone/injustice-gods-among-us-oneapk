# Injustice: Gods Among Us v3.5.1 (Mali MOD) — single-APK offline-launch build

One-file install of the agmod.org "Injustice v3.5-Mali-Mod" (unlimited money, Mali GPU
data): the MOD APK **plus both UE3AndroidOBB data files merged into the APK itself**,
with the data auto-installed on first launch, and the "must turn off your internet or
it crashes" launch bug fixed — it now launches with Wi-Fi/mobile data on.

- Source: https://agmod.org/injustice-gods-among-us-v3-5-mod-apk-data-all-android/
- Package `com.wb.goog.injustice`, version 3.5 (5013016) / data 3.5.1 (5021016),
  minSdk 23, targetSdk 31
- Engine: Unreal Engine 3 (Virtuos), **ARM32 only** (`armeabi-v7a`)
- Output: `release/InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk` — 2,732,179,133 bytes
- SHA-256: `c49795526bce7c2ec7df7a2db33d6bd7c3330abbd9dd90ffaecb21a66268a40b`
- Download: [GitHub release `v3.5.1-oneapk`](https://github.com/tmrisdaone/injustice-gods-among-us-oneapk/releases/tag/v3.5.1-oneapk)
  (two parts — GitHub's 2 GiB asset limit — join with `cat`, see release notes)

## Requirements — read before installing

- **32-bit-capable phone.** The game only ships `armeabi-v7a`. 64-bit-only phones
  (Pixel 7+, Galaxy S24+, most 2023+ devices) **cannot run it** — check
  `adb shell getprop ro.product.cpu.abilist32` contains `armeabi-v7a`.
- **Mali GPU data.** This archive variant carries the Mali GPU content. Snapdragon
  (Adreno) phones will not render correctly — get the Adreno variant instead.
- **~5.5 GB free storage**: 2.65 GB APK + 2.6 GB of data the app unpacks on first
  launch.
- Android 6.0+ (targetSdk 31 installs normally on Android 14–17; no bypass needed).
- **Uninstall any previous Injustice MOD first** (different signing certificate).

## Install

```bash
adb install -r InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk
```

or copy the APK to the phone and open it (allow install-from-unknown-sources).
The 2.6 GB APK takes a few minutes to install.

## First launch — important

1. The AIWU consent screen appears once — tap **同意 (Agree)**.
2. The game splash shows while it unpacks ~2.6 GB of bundled game data (one time only,
   roughly 10–60 s depending on the phone). **Don't tap the screen during this** —
   touching it can make Android show an "app isn't responding" dialog.
3. Watch progress if you like: `adb logcat -s InjusticePreserve` prints
   `extracting bundled OBB: main...` / `patch...`, then `already installed` on later
   launches.
4. After that, every launch goes straight to the game. Clearing app data wipes the
   unpacked copy; it simply re-unpacks next launch.

## What was fixed vs. the source MOD

- **Single APK**: both OBB data files (main + patch, 2.6 GB) are embedded in the APK
  and auto-unpacked to the app's own files directory on first launch — no manual
  `/sdcard/Android/obb/` placement, no scoped-storage permission issues.
- **Online-launch crash fixed**: the stock MOD diverts into the Google Play
  expansion-downloader flow whenever it detects internet (impossible for a re-signed
  APK → hang/crash). The launch check now always uses the local data files, with or
  without internet. The MOD itself remains fully offline by design (unlimited money,
  no server play).
- Everything else is byte-identical to the source MOD: manifest, all other dex files,
  native `libInjusticeGAU.so`, resources, AIWU SDK, ads SDKs. Old signature dropped;
  re-zipaligned and signed v1/v2/v3 with the standard preservation debug key.

Full engineering record (OBB container format, smali offsets, verification, failure
signatures): **ANALYSIS.md**.

## Verify your copy

```bash
sha256sum -c InjusticeGAU-v3.5.1-Mali-mod-oneapk.apk.sha256
```

---

Injustice: Gods Among Us © Warner Bros. Interactive Entertainment / NetherRealm
Studios. Unofficial preservation build only.