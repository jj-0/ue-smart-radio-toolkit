<!-- README.md: where every file of the released packages comes from, and where each change to upstream code is shown -->
# Origins and changes

This folder records the origin of every file in the three package zips and of every package the Toolkit is built from,
and shows every change made to upstream code. The three package zips are files of the GitHub Release v1.0
(https://github.com/HieronymusFox/ue-smart-radio-toolkit/releases/tag/v1.0); download them into `release/` to check.

| File | Contents |
|---|---|
| `MANIFEST.tsv` | One row per file of `standaloneradioapps-1.0.14.zip`, `wifi-2.2.1.383_hf.zip` and `kernel-1.0.7.zip`, and one row per package of `source/toolkit/Cargo.lock`. |
| `SOURCES.tsv` | The upstream source files that are changed and compiled into a released program (they are not shipped as files). |
| `<component>/<original path>.diff` | One unified diff per changed upstream file: the original on the `---` side, the published file on the `+++` side. |
| `../source/build/check_changes.py` | Checks this record against the zips and the originals. |

## Kinds

| Kind | Meaning |
|---|---|
| `ours` | Written for this project; no upstream file. |
| `upstream` | Byte for byte the upstream original named in the row. |
| `upstream-changed` | The upstream original with changes: the row names the diff, or `ar6000-changes.patch`, or a whole replacement with the original's SHA-256. |
| `built` | A program built from source; the last column names the build script. |
| `generated` | Made by a build: checksum lists, version files, the assembly of the stock chip firmware, the kernel's symbol list. |

Counts: 199 `ours`, 179 `upstream`, 86 `upstream-changed`, 47 `generated` and 19 `built` files in the zips; 535
crates.io packages (`upstream`) and 3 workspace crates (`ours`) for the Toolkit.

## Components

| Component | Version | Origin | License | Changed | Where the changes are |
|---|---|---|---|---|---|
| Community Firmware | 9.0.2 r17160, `baby_9.0.2_r17160.bin` (SHA-256 `c091f0e4…98b4`) inside `baby_9.0.2_r17160.zip` (SHA-256 `8fbe5c8c…2382`), built from SqueezeOS commit `dc63ce3d` | https://sourceforge.net/projects/lmsclients/files/squeezeos/baby_9.0.2_r17160.zip/download | As stated in its files | Yes: 12 applet files, `ImageViewer/ImageSourceServer.lua` (by Standalone Base's own `patch-squeezeplay-artwork.sh`), 10 files of `/usr/share/jive/jive`, `/etc/watchdog.conf`, `/lib/atheros/loadAR6000l.sh`, `/etc/init.d/wlan`, `/etc/network/wpa_action`; the kernel configuration differs only in its date line | `community-firmware-9.0.2/` |
| BusyBox in that firmware | 1.18.5 (its version string) | the firmware's `/bin/busybox` | GPL-2.0 | Binary patch of `udhcp_get_option` | `source/apps/firmware-patches/busybox_udhcp_get_option.S`, `source/build/build_patches.py` |
| `jive_alsa` in that firmware | as in 9.0.2 r17160 | the firmware's `/usr/bin/jive_alsa` | As stated in the firmware | Binary patch: a failed audio open is retried | `source/build/build_patches.py` |
| Linux kernel | 2.6.26.8-rt16 as built for that firmware (`zImage`, shipped unchanged as `Image.original`) | https://cdn.kernel.org/pub/linux/kernel/v2.6/linux-2.6.26.tar.xz and SqueezeOS `src/imx25/patches` at `dc63ce3d` | GPL-2.0 | Three patches | `source/kernel/source/kernel/` (`series`); `COPYING` is the kernel's own |
| Logitech firmware | 7.7.3 r16676 (`baby_7.7.3_r16676.bin`, SHA-256 `bc77b235…1ba2`) | Logitech's update server, archived under https://archive.lms-community.org/update/ (the exact folder is not recorded) | As stated in its files | No: `install/stock/wlan.7x` is its `/etc/init.d/wlan` | — |
| Standalone Base | 0.7.0 release `StandaloneBase-0.7.0-baby.zip` (SHA-256 `dc66873b…c62b`) | http://49.12.198.91/sbstandalonebase/StandaloneBase-0.7.0-baby.zip, as listed with this SHA-256 in the author's `packaging/releases/0.7.0.json` at tag 0.7.0 | MIT | Yes: 10 applet and web files, `storage-boot.sh`, `config.json`; `radio-front.webp` replaced | `standalone-base-0.7.0-baby/` |
| Standalone Base source | tag 0.7.0 (`0a4b50e8`) and commit `da486b85` ("Release Standalone Base 0.7.2") | https://github.com/ssbrandsma/SBStandalone-Base.git | MIT | Yes, in `sbproxy`, `sbwebserver`, `svgpngrenderer` (0.7.0) and `sbbase` (0.7.2) | `standalone-base/`, listed in `SOURCES.tsv` |
| Standalone Radio | 0.9.18 release `StandaloneRadio-0.9.18.zip` (SHA-256 `37f621c7…7667`) | http://49.12.198.91/sbstandalone/StandaloneRadio-0.9.18.zip, as listed with its SHA-1 in the same record | No license file | Yes: 8 files | `standalone-radio-0.9.18/` |
| Atheros AR6kSDK | 2.2.1 build 83, `atheros-ar6ksdk.build_sw.83.tar.gz` (SHA-256 `56878956…dda6c`) | http://ralph.irving.sdf.org/squeezeos/atheros-ar6ksdk.build_sw.83.tar.gz (the recipe's `SRC_URI`) | GPL-2.0 (host driver) | Yes: the recipe's 17 patches, then ours | `source/wifi/source/driver/ar6000-changes.patch` (against the SDK with the recipe's patches) |
| SqueezeOS recipes | commit `dc63ce3d446885c4835529b4dfca0662c695a9d4`, `poky/meta-squeezeos/packages/atheros/` | https://github.com/ralph-irving/squeezeos.git | As stated in the files | No | — |
| Atheros chip firmware | 2.1.2.62, the firmware's `/lib/atheros/athwlan.bin` | the firmware | Atheros, distributed with the driver | Yes: 102 functions replaced | `source/wifi/source/firmware/` (`asm/` reassembles the original byte for byte) |
| BusyBox | 1.38.0, `busybox-1.38.0.tar.bz2` (SHA-256 `34f9ea6f…3bb2`) | https://busybox.net/downloads/busybox-1.38.0.tar.bz2 | GPL-2.0 | No: its `LICENSE` is the apps package's `COPYING` | — |
| Mongoose | 7.24 (`mongoose.c` SHA-256 `e9da98e6…2018`, `mongoose.h` `d12bfdd9…7d3c`); replaces the author's 7.17 | https://github.com/cesanta/mongoose | GPL-2.0 or commercial | `mongoose.c` yes, `mongoose.h` no | `mongoose-7.24/` |
| libjpeg-turbo | 3.2.0, commit `c85e6b90` (`svgpngrenderer`); 3.2.1 release archive (SDL_image) | https://github.com/libjpeg-turbo/libjpeg-turbo | IJG and BSD-3-Clause | `src/jdcoefct.c` of 3.2.0 (the same bytes as in 3.2.1); 3.2.1 not changed | `libjpeg-turbo-3.2.0/` |
| SDL_image | 1.2.5 as in SqueezePlay commit `758bc110` (the dispatcher and the GD, JPEG, PNG, TIF, XPM, XXX loaders and `SDL_image.h`); 1.2.12 (BMP, GIF, LBM, PCX, PNM, TGA, XCF, XV) | https://github.com/ralph-irving/squeezeplay.git; https://www.libsdl.org/projects/SDL_image/release/SDL_image-1.2.12.tar.gz | zlib | `IMG_png.c` (1.2.5) and `IMG_gif.c` (1.2.12) | `squeezeplay/`, `sdl_image-1.2.12/` |
| libraop | commit `c14088da` | https://github.com/philippe44/libraop.git | MIT | `src/raop_server.c`, `src/raop_server.h` (`libraop_uesr.patch` and `build_airplay.py`), `src/raop_streamer.c` (`build_airplay.py`) | `libraop/` |
| crosstools | commit `306aa411` | https://github.com/philippe44/crosstools.git | See the repository | `src/cross_net.c` (`build_airplay.py`) | `crosstools/` |
| mdnssvc | commit `314b5d80` | https://github.com/philippe44/mdnssvc.git | See the repository | `mdnsd.c` (`build_airplay.py`) | `mdnssvc/` |
| libmdns, mdnssd, dmap-parser | commits in `source/build/deps_airplay.json` | https://github.com/philippe44 | See each repository | No | — |
| Mbed TLS, wolfSSL, curl, zlib, libpng | as pinned in `source/build/deps_*.json` | as pinned there | Apache-2.0, GPL-3.0, curl, zlib, libpng | No | — |
| pithos | commit in `source/build/deps_helpers.json` | https://github.com/pithos/pithos | GPL-3.0 | No: `pithos/pandora/data.py` is read when `pdrelay` is built | — |
| Rust crates | as locked in `source/toolkit/Cargo.lock` (535 packages, each with its SHA-256) | crates.io: `https://static.crates.io/crates/<name>/<name>-<version>.crate` | Per crate | No | — |

## Diffs

Each diff is exact: applied to its original it gives the published file byte for byte. A line before the `---` line
names the original and the published file. Where the published file has CRLF line ends and the original LF (the
author's sources as checked out on Windows), the diff says so and applies to the original with CRLF line ends
(`eol` column `crlf` in `SOURCES.tsv`). The diffs of `libraop`, `crosstools` and `mdnssvc` show the files as
`build_airplay.py` makes them from the pinned commits.

## Checking

    python source/build/check_changes.py --work <empty folder> [--local <folder>]... [--git <name>=<clone>]... [--offline]

The script reads the three package zips from `release/` and stops with a message naming the Release page when one is
missing. It takes each original from a `--local` folder (found by file name, checked by SHA-256; crate files by their
`Cargo.lock` checksum), from a `--git` clone, or downloads it from its address in `source/build/deps_changes.json`
(the firmware image as `build_patches.py` takes it: `release/baby_9.0.2_r17160.bin` when present, else out of the
published zip), and prints
one line per check: `ZIP` (the row's file is in its zip with that SHA-256), `COVER` (every file and every
`Cargo.lock` package has a row), `UPSTREAM` (an unchanged file equals its original), `DIFF` (a diff gives the published
file), `BUILT` (the build script exists), `RECORD` (an author's release archive matches the author's own record). It
ends with `RESULT: <passed> of <checks> pass`. The Wi-Fi driver check rebuilds the shipped driver source from the SDK
archive, the recipe's patches in the order of its `SRC_URI` (with GNU patch's default fuzz, as the firmware build applied
them) and `ar6000-changes.patch`.
