# Standalone Software for UE Smart Radio and Squeezebox Radio

| | |
|---|---|
| Supported devices | Logitech UE Smart Radio, Logitech Squeezebox Radio |
| Required firmware | Community Firmware 9.0.2 r17160 (download link below) |
| Installation | UE Smart Radio Toolkit 1.0.50 for Windows (included) |

## Overview

This software enables a UE Smart Radio or Squeezebox Radio to play iHeartRadio, TuneIn, Radio Browser,
RadioFeeds UK & Ireland, SiriusXM, LiveOne, Pandora, SoundCloud, Bandcamp and AirPlay without a music server. The apps
run on the radio. A Lyrion Music Server is not required for playback.

The software also includes heavily modified versions of the Atheros AR6002 Wi-Fi chip firmware and Wi-Fi driver, and
kernel modifications. They provide a stable Wi-Fi connection with current home Wi-Fi routers.

The UE Smart Radio Toolkit, a Windows program, installs the firmware and the packages on the radio over the local
network. It also backs up and restores a radio.

![UE Smart Radio Toolkit with three radios found and one selected](docs/images/toolkit-radios.png)

## Project Goals

The project began with five goals, but goal #6 was added (which became the Toolkit itself) in order to support the second and third radios.

1. **No server.** The radio plays streaming services on its own, with no cloud service and no always-on music server (LMS). The apps and their helper programs run on the radio.
2. **The radio's own controls.** The menus, dial, presets and buttons work as on the original product. The apps are built into the radio's own menu system.
3. **Streaming services on the radio's screen.** Internet radio (Radio Browser, TuneIn), SiriusXM and Pandora were the first targets. iHeartRadio, LiveOne, SoundCloud, Bandcamp and AirPlay were added along the way.
4. **Stable Wi-Fi.** The radio's Wi-Fi dropped and disconnected with current routers. The Wi-Fi package fixes this with passive scanning, a corrected driver and corrected chip firmware. No router change is needed.
5. **No dead radios.** Changes stay in the radio's app and data areas where possible, and the Toolkit backs up and restores a radio.
6. **Easy to apply and maintain.** The changes had to be easy to put on my second and third radios and to keep up to date there. That is why the UE Smart Radio Toolkit was made: it finds the radios on the network, installs and removes each package, and backs up and restores a radio.

## Background

The project was built using AI (Claude Code) and my three personal radios, which had been sitting in my storage unit for a few years: one Squeezebox Radio and two UE Smart Radios. Two of them had been in use until Logitech's servers went dark, but only on wired Ethernet. I remember trying a few community hacks, but the Wi-Fi never worked right for the last few years. The third had been put away long before. Two radios had the last Logitech 7.x firmware, and one had a 10.x UE firmware (it updated itself to 7.x as soon as I got it online). I found the latest 9.0.2 Community Firmware and moved one of the radios to it.

The Wi-Fi was the first order of business. I wanted the radio to work on Wi-Fi because I no longer have a good wired spot where I'd want it. I found a community write-up of the problem in the SqueezeOS (ralph-irving/squeezeos) repository on GitHub. With that I got the Wi-Fi working, but it was still unstable and not usable on my network. This turned into a complete driver and firmware effort, with the chip's firmware disassembled, studied and corrected.

The app work began with a survey of what the community had built for these radios. I saw the Lyrion Music Server, but I wasn't interested in running one. I ran one for a long time years ago, and somewhere I have thousands of MP3s that haven't been touched in over a decade. The goal here was to stream directly from the radio. Standalone Base and Standalone Radio, by ssbrandsma, already let the radio play internet radio without a server, and they became the base of this project. This brought internet radio, but what I really wanted was streaming apps, especially SiriusXM.

So for the streaming apps, I surveyed the plugins available for Lyrion Music Server to see which services had been made to work. I also looked at how the web services worked and how the Android apps on my phone worked. The app menus were laid out like the LMS plugins, and the communication was done the way the service's own web player or phone app does it.
## How It Works

The first diagram shows the radio's software with Community Firmware 9.0.2, Standalone Base 0.7.0 and Standalone
Radio 0.9.18. The second shows the same radio with the packages in this repository. The colors show where each part
comes from; the lines show the network, audio, control, and storage and setup paths.

### Before: Community Firmware with Standalone Base and Standalone Radio

![Block diagram of the radio with Community Firmware 9.0.2, Standalone Base 0.7.0 and Standalone Radio 0.9.18](docs/images/radio-before.svg)

### With the UE Smart Radio Toolkit

![Block diagram of the radio with the UE Smart Radio Toolkit's packages](docs/images/radio-toolkit.svg)

### How an App Plays

Each streaming app is a Lua menu on the radio with a small helper program in C. The helper signs in, reads the
service's JSON and, where the service's stream cannot be played directly, turns it into a plain stream. The menu hands
the stream to Standalone Radio, which plays it like a radio station.

![How the SiriusXM app plays a channel, and how the other apps differ](docs/images/radio-app-path.svg)

## Components

| Component | Version | Description |
|---|---|---|
| UE Smart Radio Toolkit | 1.0.50 | Windows program. Finds the radios on the local network, reports what is installed on each, installs and removes firmware and packages, backs up and restores a radio. |
| Standalone Radio Apps | 1.0.14 | Package installed on the radio. Adds Live Radio, iHeartRadio, SiriusXM, LiveOne, Pandora, SoundCloud, Bandcamp, AirPlay and Standalone Base, and updates the Home menu and icons. |
| Custom Wi-Fi Package | 2.2.1.383_hf | Package installed on the radio. Installs an updated Wi-Fi driver and updated Wi-Fi chip firmware. Resolves playback stalls, reconnect delays and dropouts. |
| Kernel Package | 1.0.7 | Optional package installed on the radio. Installs a Linux kernel with three corrections to SDIO interrupt handling, the interface used by the Wi-Fi chip. Also contains the stock kernel. |
| Community Firmware | 9.0.2 r17160 | Firmware image for the radio, as published by the Lyrion community. Not modified. |

## Compatibility

| Component | Requirement |
|---|---|
| Standalone Radio Apps | Community Firmware 9.0.2 r17160 |
| Kernel Package | Community Firmware 9.0.2 r17160 |
| Custom Wi-Fi Package | Hardware revision below 9. Logitech firmware 7.4.0 to 7.7.3, or Community Firmware 8 or 9. |
| UE Smart Radio Toolkit | Windows. The PC and the radio on the same network. Remote Login (SSH) enabled on the radio. |

The `README.md` in each package lists its complete requirements.

A radio with UE Smart Radio firmware (version 10 or later) must first be converted to Squeezebox Radio firmware. The
procedure is described by the Lyrion project: <https://lyrion.org/getting-started/migrate-from-uesr/>.

## Download

The files are on the [Release page](https://github.com/HieronymusFox/ue-smart-radio-toolkit/releases/tag/v1.0).

| File | Contents |
|---|---|
| `UESmartRadioToolkit.exe` | UE Smart Radio Toolkit. A single executable. No installation is required. |
| `wifi-2.2.1.383_hf.zip` | Custom Wi-Fi Package. |
| `standaloneradioapps-1.0.14.zip` | Standalone Radio Apps. |
| `kernel-1.0.7.zip` | Kernel Package. |
| `SHA256SUMS` | SHA-256 checksums of the four files. |

Community Firmware 9.0.2 r17160 is published by the Community Firmware project:
<https://sourceforge.net/projects/lmsclients/files/squeezeos/baby_9.0.2_r17160.zip/download>. The zip holds the
firmware image `baby_9.0.2_r17160.bin`.

The release notes of each component are in [`release/`](release).

## Installation

1. On the radio, enable Remote Login: Home > Settings > Advanced > Remote Login > Enable SSH.
2. On the PC, run `UESmartRadioToolkit.exe`.
3. Copy the firmware image `baby_9.0.2_r17160.bin` (taken out of the downloaded zip) and the three package files to the
   `Packages` folder in the Toolkit's data folder. The data folder is shown at the bottom of the Toolkit window. Click
   Search again.
4. Select the radio.
5. Backup card: click Back up. A backup takes about 15 minutes.
6. Firmware card: if the radio does not have Community Firmware 9.0.2 r17160, click Select package, select the firmware
   image, then click Install. On the radio, start the update under Home > Settings > Advanced > Software Update.
7. Wi-Fi update card: click Select package, select the package, then click Install.
8. Apps card: click Select package, select the package, then click Install.
9. Kernel card (optional): click Select package, select the Modified kernel, then click Install.

The radio restarts after each installation. The packages can be installed in any order.

Each package can also be installed without the Toolkit, from a shell on the radio. The commands are in the `README.md`
in the package.

## Apps

| App | Location on the radio | Account |
|---|---|---|
| Live Radio | Home | None |
| iHeartRadio | Home > Live Radio | None |
| SiriusXM | Home > Live Radio | SiriusXM account required |
| LiveOne | Home > On-Demand | Optional |
| Pandora | Home > On-Demand | Pandora account required (free or paid) |
| SoundCloud | Home > On-Demand | None |
| Bandcamp | Home > On-Demand | None |
| AirPlay | Settings > AirPlay | None |
| Standalone Base | Settings > Standalone Base | None |

- Live Radio contains My Radio Stations, Search, iHeartRadio, TuneIn, Radio Browser, RadioFeeds UK & Ireland and
  SiriusXM. Search covers iHeartRadio, Radio Browser and TuneIn, and SiriusXM on a radio signed in to SiriusXM.
- The six preset buttons play saved stations.
- AirPlay makes the radio an AirPlay 1 audio receiver. The receiver uses a 5-second start buffer.

The functions of each app are listed in [`release/RELEASE_NOTES_Apps.md`](release/RELEASE_NOTES_Apps.md).

### Menus

| Home | Live Radio | Live Radio, continued |
|---|---|---|
| ![Home menu](docs/images/radio-home.png) | ![Live Radio menu](docs/images/radio-live-radio.png) | ![Live Radio menu, lower part](docs/images/radio-live-radio-2.png) |

| On-Demand | Settings | Passive scanning |
|---|---|---|
| ![On-Demand menu](docs/images/radio-on-demand.png) | ![Settings menu with AirPlay](docs/images/radio-settings-airplay.png) | ![Passive scanning setting](docs/images/radio-passive-scanning-text.png) |

### App Menus

| iHeartRadio | TuneIn | Radio Browser |
|---|---|---|
| ![iHeartRadio menu](docs/images/radio-app-iheartradio.png) | ![TuneIn menu](docs/images/radio-app-tunein.png) | ![Radio Browser menu](docs/images/radio-app-radio-browser.png) |

| RadioFeeds UK & Ireland | SiriusXM | LiveOne |
|---|---|---|
| ![RadioFeeds menu](docs/images/radio-app-radiofeeds.png) | ![SiriusXM menu](docs/images/radio-app-siriusxm.png) | ![LiveOne menu](docs/images/radio-app-liveone.png) |

| Pandora | SoundCloud | Bandcamp |
|---|---|---|
| ![Pandora menu](docs/images/radio-app-pandora.png) | ![SoundCloud menu](docs/images/radio-app-soundcloud.png) | ![Bandcamp menu](docs/images/radio-app-bandcamp.png) |

## Building From Source

Every released program can be rebuilt from this repository and public sources, and compared with the released file:

    git clone --recurse-submodules https://github.com/HieronymusFox/ue-smart-radio-toolkit.git
    python ue-smart-radio-toolkit/source/build/fetch_all.py --cache <cache folder>
    python ue-smart-radio-toolkit/source/build/build_helpers.py --work <work folder> --cache <cache folder>

`fetch_all.py` downloads every third-party source and checks it against its pinned checksum or commit; each
`build_*.py` then builds one group of programs and prints `MATCH` for each file equal to the release. The tools,
their versions and every script are listed in [`source/build/README.md`](source/build/README.md). Where every file
comes from, and every change to third-party code, is recorded in [`changes/`](changes).

## Related Projects

This software is based on three community projects. It is not part of those projects and is not supported by their
authors.

| Project | Use in this software | Address |
|---|---|---|
| Lyrion Music Server and the Community Firmware for Squeezebox players | The packages are installed on Community Firmware 9.0.2 r17160. Playback does not use the music server. | <https://lyrion.org>, <https://github.com/LMS-Community/slimserver>, <https://github.com/ralph-irving/squeezeos>, <https://github.com/ralph-irving/squeezeplay> |
| Standalone Base and Standalone Radio | Standalone Radio Apps contains modified versions of Standalone Base 0.7.0 and Standalone Radio 0.9.18. They provide storage, the configuration page served by the radio, and radio playback without a server. The changes are commits on the authors' own code in this repository's branches [`standalone-base/ue-smart-radio`](https://github.com/HieronymusFox/ue-smart-radio-toolkit/tree/standalone-base/ue-smart-radio) (from tag 0.7.0; [all changes](https://github.com/HieronymusFox/ue-smart-radio-toolkit/compare/standalone-base-0.7.0...standalone-base/ue-smart-radio)), [`standalone-base/ue-smart-radio-sbbase`](https://github.com/HieronymusFox/ue-smart-radio-toolkit/tree/standalone-base/ue-smart-radio-sbbase) (from the 0.7.2 release commit; [all changes](https://github.com/HieronymusFox/ue-smart-radio-toolkit/compare/standalone-base-0.7.2-da486b8...standalone-base/ue-smart-radio-sbbase)) and [`standalone-radio/ue-smart-radio`](https://github.com/HieronymusFox/ue-smart-radio-toolkit/tree/standalone-radio/ue-smart-radio) (from tag 0.9.18; [all changes](https://github.com/HieronymusFox/ue-smart-radio-toolkit/compare/standalone-radio-0.9.18...standalone-radio/ue-smart-radio)). | <https://github.com/ssbrandsma/SBStandalone-Base>, <https://github.com/ssbrandsma/SBStandalone-Radio> |
| Atheros AR6002 Wi-Fi driver (AR6kSDK), as included in the Community Firmware | The Custom Wi-Fi Package contains a modified version of this driver and of the Wi-Fi chip firmware. | <https://github.com/ralph-irving/squeezeos> |

**Standalone Base and Standalone Radio are modified.** The update functions of both are disabled in Standalone Radio
Apps. Do not install a release of Standalone Base or Standalone Radio from their author on a radio with this package:
it replaces the modified files and the apps stop working. Updates are provided as a new Standalone Radio Apps package.

[`CREDITS.md`](CREDITS.md) lists each third-party component, its license and the changes made to it.

## Repository Layout

| Folder or file | Contents |
|---|---|
| [`CHANGELOG.md`](CHANGELOG.md) | Each release and the versions of its components. |
| [`release/`](release) | The release notes and checksums of the downloads on the Release page. |
| [`source/toolkit/`](source/toolkit) | Source of the UE Smart Radio Toolkit (Rust). |
| [`source/apps/`](source/apps) | Source of Standalone Radio Apps: the package files, the helper programs (C) and the modified Standalone Base programs. |
| [`source/wifi/`](source/wifi) | Source of the Custom Wi-Fi Package: the driver, the chip firmware and the scripts. |
| [`source/kernel/`](source/kernel) | Source of the Kernel Package: three kernel patches, the kernel configuration and the installer. |
| [`upstream/`](upstream) | Links to the third-party originals at the exact versions used: Standalone Base 0.7.0, Standalone Radio 0.9.18 and libraop in their authors' repositories (git submodules), and where the other originals are published. |
| [`changes/`](changes) | Where every released file comes from, and every change to third-party code as a diff against its original, with a script that checks them. |
| [`source/build/`](source/build) | Scripts that rebuild every released program from this repository and public sources and compare it with the released file. |
| [`docs/GOALS.md`](docs/GOALS.md) | The project's goals as set at the start. |
| [`docs/images/`](docs/images) | Images used on this page. |

Branches `standalone-base/ue-smart-radio`, `standalone-base/ue-smart-radio-sbbase` and `standalone-radio/ue-smart-radio`
hold Standalone Base and Standalone Radio as their author released them, with the changes made for this software as
commits on top.

## Status

This project is provided as is and is not maintained. The commit history was put in order from the development records: each change is its own commit, dated when the work was done, so anyone can see how the code came to be and take what is useful.

The code was written with Claude Code, an AI coding tool, under my direction and testing on my own radios.
## License

The code written for this software is released under the MIT License. See [`LICENSE`](LICENSE).

The Wi-Fi driver, the kernel patches and the modified `busybox` are derived from GPL-2.0 code and remain under the GNU
General Public License, version 2. Other third-party components remain under their licenses. See
[`CREDITS.md`](CREDITS.md).

Logitech, UE Smart Radio, Squeezebox, Lyrion, AirPlay and the names of the streaming services are trademarks of their
owners. This software is not affiliated with or endorsed by them.
