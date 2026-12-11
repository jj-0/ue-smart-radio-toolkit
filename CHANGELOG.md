# Changelog

Each release of UE Smart Radio Toolkit and its packages, newest first. The downloads of each release are on its
Release page; the full list of changes in each component is in its release notes in `release/`.

## Unreleased

| Component | Version | Release notes |
|---|---|---|
| Custom Wi-Fi Package | 2.2.1.383_hf | [`release/RELEASE_NOTES_Wifi.md`](release/RELEASE_NOTES_Wifi.md) |

- Custom Wi-Fi Package: the radio appears on the network under its own name again. The rejoin helper's DHCP
  requests sent the fixed name `SqueezeboxRadio`; they now send the hostname in `/etc/hostname`, as `wpa_action`
  does. The driver and chip firmware are unchanged from 2.2.1.382_hf.

The other components are unchanged from 1.0.

## 1.0 (2026-12-08)

First public release.

| Component | Version | Release notes |
|---|---|---|
| UE Smart Radio Toolkit | 1.0.50 | [`release/RELEASE_NOTES_Toolkit.md`](release/RELEASE_NOTES_Toolkit.md) |
| Standalone Radio Apps | 1.0.14 | [`release/RELEASE_NOTES_Apps.md`](release/RELEASE_NOTES_Apps.md) |
| Custom Wi-Fi Package | 2.2.1.382_hf | [`release/RELEASE_NOTES_Wifi.md`](release/RELEASE_NOTES_Wifi.md) |
| Kernel Package | 1.0.7 | [`release/RELEASE_NOTES_Kernel.md`](release/RELEASE_NOTES_Kernel.md) |

The packages are installed on Community Firmware 9.0.2 r17160. Every released program can be rebuilt from this
repository (`source/build/`); every file's origin and every change to third-party code are recorded in `changes/`.
