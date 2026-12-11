# Custom Wi-Fi Package for UE Smart Radio and Squeezebox Radio

| | |
|---|---|
| Version | 2.2.1.383_hf |
| Supported devices | UE Smart Radio and Squeezebox Radio, hardware revision below 9 (Atheros AR6002 Wi-Fi chip, revision 2) |
| Required firmware | Squeezebox Radio firmware with Linux kernel 2.6.26.8-rt16: Logitech 7.4.0 to 7.7.3, Community Firmware 8 and 9. SSH enabled. |

## Overview

This package installs an updated Wi-Fi driver, updated Wi-Fi chip firmware, updated startup and network scripts, and a
rejoin helper. It resolves playback stalls, reconnect delays, dropouts on router channel switches, Wi-Fi restart hangs
and missing DHCP leases. No kernel change is required.

All package files are installed in `/etc/ar6000`, which is preserved by a firmware update. The stock driver, chip
firmware and load script in `/lib/atheros` are not modified. The radio uses them automatically when the package is
disabled, is not compatible with the installed firmware, or fails to start.

Resolved issues, changed defaults and known issues are listed in `RELEASE_NOTES.md`.

## Compatibility

Supported:

- UE Smart Radio and Squeezebox Radio with hardware revision below 9 (AR6002 revision 2, TARGET_VERSION 0x20000188).
- Firmware with kernel release 2.6.26.8-rt16. Verified against twenty firmware images: the twelve Logitech builds from
  7.4.0 r7790 to 7.7.3 r16676, and Community Firmware 8.0.1 r16924, 8.5.0 r16962, 8.5.3 r16974, 9.0.1 r17084 and
  9.0.2 r17124, r17146, r17157 and r17160.

Not supported:

- Hardware revision 9 and later (AR6xx3 Wi-Fi chip). The installer stops.
- UE Smart Radio firmware (version 10 and later). The installer stops. A radio updated to this firmware with the
  package installed uses the stock Wi-Fi software.
- Other AR6002 chip revisions, other kernel releases, and kernels that reject the driver. The stock driver and firmware
  are used and the reason is logged.

Compatibility is checked on the radio at installation and at every Wi-Fi start, not from a list of firmware versions.
The checks are: kernel release 2.6.26.8-rt16; the stock `/lib/atheros/loadAR6000l.sh` and chip tools are the ones the
package was built from; the firmware's `/etc/init.d/wlan` and `/etc/network/wpa_action` are recognized; and the kernel
loads the driver. On a firmware build that is not in the verified list, the installer reports this and proceeds if the
checks pass.

## Installation

### UE Smart Radio Toolkit

1. Copy `wifi-2.2.1.383_hf.zip` to the Toolkit's Packages folder.
2. Select the radio. On the Wi-Fi update card, click Select package and choose this package.
3. Click the Install or Update button. The radio restarts when the installation is complete.

### Manual

1. Copy the package folder to the radio:

       scp -O -r <package-folder> root@<radio-ip>:/tmp/firmware-driver

2. Check compatibility and checksums. This makes no changes:

       sh /tmp/firmware-driver/install.sh --check

3. Install and restart:

       sh /tmp/firmware-driver/install.sh && reboot

`--check` verifies the hardware revision, firmware, kernel release, stock scripts, chip revision (when Wi-Fi is
running), package checksums and free flash space.

If the installation is interrupted, run the same command again.

| Exit code | Meaning |
|---|---|
| 0 | Completed. |
| 1 | Stopped by a check. Nothing was changed. |
| 2 | Incorrect usage. |
| 3 | Stopped before completion. Run the same command again. |

### Changes Made to the Radio

- Writes the package to `/etc/ar6000/`, including a copy of `install.sh` for later `--check` and `--uninstall`.
- Replaces `/etc/init.d/wlan` and `/etc/network/wpa_action` with the package versions. The originals are saved as
  `/etc/ar6000/own/wlan` and `/etc/ar6000/own/wpa_action`. A start script with lines the package does not recognize is
  kept in use, with only its load-script calls changed and two lines added for the rejoin helper. The start scripts of
  all firmware from 7.4.0 to 9.0.2 are recognized.
- Adds one marked block to `/etc/init.d/rcS.local` (created if absent). The block runs the package guard at the end of
  each boot.
- Creates `/etc/ar6000.custom`, which enables the package. This file is written last, after all files are copied and
  verified.

The installer does not write to `/lib`, the kernel, the flash partitions or the boot loader.

The installer stops without making changes if a script installed by this package was modified afterwards, or if
`/etc/network/wpa_action` contains lines it does not recognize. `--force` installs anyway and saves the existing file
in `/etc/ar6000/own/`; `--uninstall` restores it. The installer always stops if `/lib/atheros/loadAR6000l.sh` is not
the stock file.

## Verification

After the restart, over SSH:

    cat /tmp/fw_in_use
    # Expected: /etc/ar6000/athwlan.bin
    # /lib/atheros/athwlan.bin: the stock driver and firmware are running. The log gives the reason:

    grep 'wlan:' /var/log/messages

    cat /sys/module/ar6000/parameters/connect_ctrl
    # Expected: 32

    head -n 1 /etc/ar6000/VERSION
    # Expected: package 2.2.1.383_hf (the custom firmware/driver package)

    sh /etc/ar6000/install.sh --check
    # Reports compatibility and the guard status for this boot

## Driver Selection and Fallback

The package driver and firmware are always loaded together, and the stock driver and firmware are always loaded
together. The package set is loaded when all of the following are true: the compatibility checks pass,
`/etc/ar6000.custom` exists, `/etc/ar6000.stock` does not exist, the kernel has not rejected the driver, no fallback is
in effect, and the chip is AR6002 revision 2.

| Condition | Result |
|---|---|
| Compatibility checks fail | The stock load script runs unchanged. The reason is logged and written to `/tmp/ar6000.gate`. |
| The kernel rejects the package driver | The stock set is loaded in the same start. The rejection is recorded in `/etc/ar6000/refused` and the driver is not tried again until the kernel or the package changes. |
| A start with the package set fails | The stock set is loaded in the same start. The failure is counted in `/etc/ar6000.boots`. |
| Two failed starts in a row | The next boot uses the stock set. If that start is still good after 3 minutes, the count is cleared and the following boot uses the package set. |

A start is good when the driver is loaded, the firmware is written to the chip, the chip reports ready, the Wi-Fi
interface has the chip's MAC address and the driver responds to a request. Joining a network is not required, so a
radio that is out of range does not fall back. A start within the first 2 minutes after boot is counted before the
driver loads, and the count is cleared 3 minutes later if the chip is still responding.

All decisions are logged in `/var/log/messages` in lines that begin with `wlan:`.

## Configuration

Restart the radio after each change.

| Setting | Effect |
|---|---|
| Create `/etc/ar6000.stock` | Uses the stock driver and firmware without uninstalling. Delete the file to return to the package. |
| Delete `/etc/ar6000.boots` | Ends a fallback. Running `sh install.sh` again has the same effect. |
| Create `/etc/ar6000.nofollow` | Disables following of access point channel switches. |
| Create `/etc/ar6000.nounhold` | Disables the rejoin helper. |
| `activescan=on` in `/etc/wlan.conf` | Enables active scanning. The default is passive scanning. |
| `filterall=on`, `maxperf=on`, `gonly=on` in `/etc/wlan.conf` | Enable `--filter=all`, `--power maxperf` and 802.11g-only mode. All are off by default, as in Community Firmware 9.0.2. The Logitech 7.x start script always enabled the first two. |

The `/etc/wlan.conf` settings apply with both the package and the stock driver.

## Firmware Updates

A firmware update preserves `/etc`, including `/etc/ar6000`.

| Updated to | Behavior |
|---|---|
| Community Firmware 9.0.1 and later | The update sets the package start script aside. The first boot uses the stock driver. The guard then restores the package start script, and the package is active from the next restart. |
| Logitech 7.x, Community Firmware 8 | The first Wi-Fi start uses the stock driver. The guard then restores the package scripts, and the package is active from the next restart or the one after. |
| An unsupported firmware | The package scripts are removed and the stock Wi-Fi software is used. The files in `/etc/ar6000` remain and are checked again after the next firmware change. |
| Factory reset | The package is erased. Install it again. |

`/tmp/ar6000.guard` shows the guard status for the current boot (`in place`, `returns at the next restart`, or
`waiting:` with a reason). The log has it in lines that begin with `wlan: guard:`. If another program rewrites
`/etc/init.d/rcS.local` without the package block, run `sh install.sh` again.

## Rejoin Helper

`/etc/ar6000/wifi-unhold.sh` is started by `/etc/init.d/wlan` when Wi-Fi is running and stopped when Wi-Fi stops. It
runs with both the package and the stock driver, and logs with the tag `wifi-unhold`.

| Function | Description |
|---|---|
| Rejoin after a router restart | After a slow or failed join, `wpa_supplicant` 2.9 can place the network on a temporary hold and end every association until the radio is restarted. The helper clears the hold and the failure counts. |
| No 30-second wait | After a failed join, `wpa_supplicant` can wait 30 seconds for a scan-complete signal that the driver does not send. The helper requests a scan, which sends the signal. |
| Return to Wi-Fi when Ethernet is unplugged | When the Ethernet link is lost, the helper switches the radio to the Wi-Fi network it last used (recorded in `/etc/wifi-last`). Without a saved Wi-Fi network the radio stays on Ethernet. |

A network that was disabled by the user is not re-enabled by the first two functions.

With `wpa_supplicant` 2 and later (Community Firmware 9) the helper responds to `wpa_supplicant` events. With
`wpa_supplicant` 0.6.9 (Logitech 7.x) it reads the connection state every 3 seconds.

## Uninstallation

In the Toolkit, click Remove on the Wi-Fi update card.

Manually, on the radio:

    sh /etc/ar6000/install.sh --uninstall && reboot

The uninstaller disables the package, restores the firmware's `/etc/init.d/wlan` and `/etc/network/wpa_action` (or a
file saved by `--force`), removes the package block from `/etc/init.d/rcS.local`, and removes `/etc/ar6000`,
`/etc/ar6000.custom`, `/etc/ar6000.boots`, `/etc/ar6000.nofollow`, `/etc/ar6000.stock`, `/etc/ar6000.nounhold` and
`/etc/wifi-last`. The stock Wi-Fi software is used after the restart.

`sh /tmp/firmware-driver/install.sh --uninstall`, run from the package folder, does the same. Uninstallation does not
change the kernel.

## Package Contents

- `install.sh`: installer and uninstaller (`--check`, `--uninstall`, `--force`).
- `install/etc/ar6000/`: the files installed on the radio as `/etc/ar6000/`:
  - `ar6000.ko`: AR6002 Wi-Fi driver.
  - `athwlan.bin`: AR6002 Wi-Fi chip firmware.
  - `VERSION`: package version, MD5 checksums and the values used by the compatibility checks.
  - `loadAR6000l.sh`: load script. Runs in place of the stock `/lib/atheros/loadAR6000l.sh` and passes control to it
    when the package is not compatible.
  - `wlan`: Wi-Fi start script (the Community Firmware 9.0.2 file with marked additions).
  - `wpa_action`: connect action (starts or renews the DHCP client).
  - `wifi-unhold.sh`: rejoin helper.
  - `guard.sh`: compatibility checks, and restoration of the start script after a firmware update.
  - `wlan.known`, `action.known`: the firmware script lines recognized by the package.
- `install/stock/`: stock firmware files included for reference (`loadAR6000l.sh`, `wpa_action`, `wlan.7x`). The
  installer uses `loadAR6000l.sh` to restore the stock load script if it was replaced.
- `package.ini`, `state.sh`, `MD5SUMS`: used by the UE Smart Radio Toolkit.
- `source/driver/`: complete patched driver source (`host/`, `include/`) and `ar6000-changes.patch`, the changes
  relative to Community Firmware 9.0.2.
- `source/firmware/`: chip firmware build kit: C source for the 102 modified functions, `fw.h`, `fw_protos.h`, the
  stock firmware 2.1.2.62 as assembly source (`asm/`), build scripts (`tools/`), `expected_checksums.txt` and
  `BUILDING.md`.
- `RELEASE_NOTES.md`: resolved issues, changed defaults, known issues.
- `SHA256SUMS`: SHA-256 checksums of every file in this package.
- `COPYING`: GNU General Public License, version 2.

## Source and Licenses

- **Driver** (GNU GPL v2, see `COPYING`). Source is in `source/driver/`. `source/driver/BUILDING.md` lists the public
  sources and tools with their checksums (Linux 2.6.26, the SqueezeOS kernel patch series, Sourcery G++ Lite 2010q1-202,
  GNU make 3.81), the commands to prepare the 2.6.26.8-rt16 kernel tree and build the module with
  `source/driver/build.sh`, and how to compare the result with the released module (`source/driver/tools/compare_ko.py`).
  The kernel configuration and `Module.symvers` are in `source/driver/kernel/`.
- **Chip firmware.** Based on Atheros firmware 2.1.2.62 as shipped on the radio, with 102 functions replaced.
  `source/firmware/BUILDING.md` names the toolchain (Espressif `xtensa-esp-elf`, release `esp-16.2.0_20261109`:
  GCC 16.2.0, binutils 2.47) and gives the commands that build the stock 2.1.2.62 image and this package's image with
  `source/firmware/tools/build_firmware.py`. Each build compares the size, MD5 and SHA-256 of its result with
  `source/firmware/expected_checksums.txt`. The build is verified on Windows and on Linux.
