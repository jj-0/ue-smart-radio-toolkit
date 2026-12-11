# Release Notes — Custom Wi-Fi Package 2.2.1.383_hf

Package Version: 2.2.1.383_hf
Applies To: UE Smart Radio and Squeezebox Radio (AR6002 revision 2, hardware revision below 9)
Required OS: Squeezebox Radio firmware with Linux kernel 2.6.26.8-rt16 (Logitech 7.4.0 to 7.7.3, Community Firmware 8 and 9)

## Summary

This package installs an updated AR6002 Wi-Fi driver, Wi-Fi chip firmware, startup and DHCP scripts and a rejoin helper on Squeezebox Radio firmware (Logitech 7.4.0 to 7.7.3, Community Firmware 8 and 9). It resolves playback stalls, reconnect delays, dropouts on router channel switches, Wi-Fi restart hangs and missing DHCP leases. It runs on the unmodified firmware kernel; no kernel change is required. All package files are installed in `/etc/ar6000`, which is preserved by a firmware update. The stock files in `/lib` are not modified. Compatibility is checked on the radio at every Wi-Fi start.

Fixes are listed in two sections. "UE Smart Radio Related Fixes" lists corrections for faults that can occur on this radio in normal use. "General AR6002 Fixes", at the end, lists corrections for faults that do not occur on this radio in normal use: code for modes and commands the radio does not use, conditions that arise only after another failure or under test, and corrections whose effect on this radio has not been determined.

## UE Smart Radio Related Fixes

### Wi-Fi Driver (`ar6000.ko`)
- Resolves a Wi-Fi hang under mixed traffic (for example a large transfer while other kinds of traffic start): the chip waited for a data synchronization marker that the driver could not send, because every transmit credit was held by the chip on endpoints it had already paused for that same synchronization; only a driver reload brought Wi-Fi back. Every data service now keeps one transmit credit of its own (`htc_credit_reserve`, 0 disables it; the read-only parameter `htc_credits` shows the driver's credit state).
- Resolves an issue where missed SDIO card interrupts left received packets waiting on the chip, causing multi-second stalls during audio playback.
- Resolves an issue where disconnecting via `wpa_supplicant` triggered a 10-second search for a random SSID, delaying reconnects by 10 to 40 seconds.
- Resolves an issue where the radio dropped its connection whenever an access point announced a Wi-Fi channel switch.
- Resolves an issue where unloading the driver during a Wi-Fi restart could hang `rmmod`.
- Resolves an issue where a late chip interrupt during a Wi-Fi restart left the host SDIO interrupt counter negative, disabling card interrupts until the next reboot.
- Resolves a memory leak in the report of PMKID candidates to `wpa_supplicant` (one buffer per candidate at every rejoin).
- Resolves unaligned memory accesses in the receive path, which the processor had to trap and emulate while streaming.
- Resolves a race after an access point's channel switch: when the rejoin completed just as the driver's hold time ran out, the driver could report the disconnect after the new connection, so `wpa_supplicant` treated a connected radio as disconnected. The hold timer and the connect report now settle this under the driver's lock, in the order the events happened (counter `csa_hold_raced`).
- When a join begins, the driver hides only the chip's answer to that join's own disconnect request, and only once. The answer to an earlier disconnect request is reported instead of being taken for the join's (`join_disc_match`, 0 disables it; counters `join_disc_earlier`, `disc_answers_lost`, `disc_cmd_idle`, `disc_answer_unmatched`).
- The association request and response elements reach `wpa_supplicant` once, as binary events, instead of a second time as text events limited in length (`associe_custom=1` sends the text events as well).
- Resolves a possible hang when the driver was unloaded while a Wi-Fi settings or status request (for example `iwconfig`) was waiting for the driver: the driver's lock is now given back once the chip's message endpoints are stopped.
- Resolves a race in which the set of active traffic streams could change between two reads while the driver sent a data synchronization message to the chip; it is now read once, under the lock.
- Resolves shutdown ordering issues where timers and receive-buffer refill work could run after the driver began tearing down.
- Works with the firmware's cut long beacons: an element cut off at the end of a cut beacon report is discarded instead of being read as complete.

### Wi-Fi Chip Firmware (`athwlan.bin`)
Based on stock Atheros firmware 2.1.2.62 with 102 functions corrected and the remaining 694 functions unchanged (image size 176,613 bytes; the stock image is 177,073 bytes).

- **Receive buffers of 800 bytes.** The chip's 11,952-byte receive ring is divided into 14 buffers of 800 bytes instead of 21 of 520 (the same 7 full-size frames of streaming queue depth), so beacons and probe responses of up to 800 bytes are received whole.
- **Long beacons are cut, not dropped.** A beacon or probe response longer than 800 bytes is processed from its first 800 bytes instead of being dropped, so networks with long beacons can be found and joined, and the rest of the frame's receive buffers are returned to the chip's receive ring (stock firmware lost one buffer for good per extra buffer). A cut beacon does not make the radio drop its connection or remove the network's entry, and does not clear the WMM, WPA/RSN, pre-authentication or protection settings learned from a whole frame. What lies beyond the first 800 bytes is not seen (see Known Issues). Other management frames longer than 780 bytes are dropped.
- **Unencrypted data frames are refused once encryption keys are installed.** A frame without encryption arriving on a protected connection is not passed to the radio.
- **Only key-exchange frames pass during the key handshake.** Between association and the installation of the encryption key (the WPA/WPA2 4-way handshake), only EAPOL frames are passed to the radio; stock firmware passed on any unencrypted data frame from the access point's address in that window.
- Resolves an issue where following an access point's channel switch looked up the target channel by channel number instead of frequency.
- Resolves issues where an invalid, canceled, or mismatched Channel Switch Announcement could leak a power-save awake reference, read invalid memory, or leave channel flags modified.
- Resolves an issue where a canceled off-channel operation could leave the data transmit queues paused in fake-sleep state.
- Resolves issues where running out of small transmit buffers could halt the chip, wedge a power-save sleep transition, or dereference a NULL pointer when sending a PS-Poll frame; and the result of sending the power-save null frame is now used, so entering power save no longer waits for the completion of a frame that was never sent.
- Resolves an issue where transmit queues 1 through 4 were skipped during drain timeouts, stranding queued frames.
- Resolves a fatal assertion and memory overwrite when a modern WPA2/WPA3-Transition or PMF router advertises an RSN or WPA element longer than 30 bytes.
- Resolves stack and disconnect issues from a malformed authentication frame or an association response carrying five or more TSPECs.
- Resolves unsigned transmit-power underflows on multi-triplet 802.11d/802.11h access points.
- Resolves a WMI channel-list reply issue where the event could report an oversized reply payload length.
- Resolves a 64-bit TSF timer wraparound hazard in beacon timer configuration when reading the split 32-bit timer registers across a low-word rollover.
- Resolves a stalled transmit-completion interrupt race by bounding the transmit-reap retry to a single retry pass when hardware still holds a completed descriptor after polling; only a first-pass queue stall triggers the retry.
- Resolves statistics-clear truncation where the preserved rate words across `GET_STATISTICS` lost their upper 3 bytes (turning `-1` or high rate values into `0..255`).
- Resolves an off-by-one basic-rate scan past the end of the rate set when selecting 802.11g CCK protection rates, and corrects a scan-dwell debug log argument order mismatch.
- Cisco Compatible Extensions (CCX) frames received over the air: traffic-stream reports are not sent without a free buffer or for a stream that does not exist, and their roam-count and delay statistics are computed correctly; the previous-access-point report is sent only once and only when one was recorded.
- A misleading medium-time log line is no longer printed.

### Startup and Network Scripts (`loadAR6000l.sh`, `wpa_action`, `wifi-unhold.sh`)
- Resolves an issue where long active-scan probe responses from some routers caused the Wi-Fi receiver to stop hearing traffic (passive scanning is now enabled by default).
- The passive scan dwell is 120 ms per channel instead of the chip's default 50 ms, which is half a beacon interval.
- Resolves an issue where restarting Wi-Fi stopped `udhcpc` and did not restart it, leaving the radio connected without renewing its IP address.
- Resolves an issue where rapid `CONNECTED` events could spawn duplicate `udhcpc` processes; when more than one DHCP client is found for the Wi-Fi interface, one is kept (the one the client's pid file names) and the others are stopped without releasing the address.
- The rejoin helper `/etc/ar6000/wifi-unhold.sh` clears `wpa_supplicant` 2.9's temporary hold on the network, which after one slow join (for example a router restart) could keep the radio from rejoining until it was rebooted, and it ends the 30-second scan wait after a failed join.
- Resolves an issue where the radio appeared on the network as `SqueezeboxRadio` instead of its own name: the rejoin helper's DHCP requests, which usually obtain the lease after a join, sent that fixed name. They now send the radio's configured hostname (`/etc/hostname`), as `wpa_action` does.

## Other Changes

Features, diagnostics and installer behavior.

### Wi-Fi Driver (`ar6000.ko`)
- At load the driver detects a kernel that carries the SDIO interrupt fixes (`hif_kernel_fixed` reads 1) and then switches off its workarounds for the stock kernel's SDIO interrupt handling; on the stock kernel they stay on (`hif_kernel_fixed` 0). `hif_kernel_force` overrides the detection.
- The driver's built-in defaults match the settings the package ships (`irqpoll_ms` 100, `nonet_keep_profile` 0, `bmienable` 1), so the driver behaves the same when loaded by hand.
- Scan-table entries are allocated without sleeping, as in the stock driver (`node_alloc_sleep=1` allows sleeping).
- An option that skips some transmit-credit requests to the chip is off by default (`htc_seek_once` 0, the stock behavior).
- The driver counts beacon reports that the firmware cut (`bss_cut_frames`).
- Diagnostic counters tell a late card interrupt from a lost one when the missed-interrupt poll finds work (`irqpoll_classify`, off by default; counters `irqpoll_cls_late`, `irqpoll_cls_masked`, `irqpoll_cls_lost`, `irqpoll_cls_chip`, `irqpoll_cls_unknown`).
- Disconnect reasons and 802.11 status codes are written to the kernel log.

### Startup and Network Scripts (`loadAR6000l.sh`, `wlan`, `wifi-unhold.sh`, `install.sh`)
- `/tmp/fw_in_use` names the chip firmware in use (package or stock). Every decision of the startup script is logged in `wlan:` lines.
- The rejoin helper returns the radio to its Wi-Fi network when the Ethernet cable is unplugged. It is started and stopped by `/etc/init.d/wlan`, which the package replaces with its own version (the 9.0.2 file with marked additions). `/etc/ar6000.nounhold` disables the helper.
- All package files are in `/etc/ar6000` (driver, chip firmware, `VERSION`, load script, start script, connect action, rejoin helper, guard, a copy of the installer, and in `own/` the original start script and connect action). Only `/etc/init.d/wlan` and `/etc/network/wpa_action` are replaced, and one marked block is added to `/etc/init.d/rcS.local`. Nothing is written to `/lib`; the stock tools and chip data are used in place.
- A start with the package driver and firmware that fails (driver not loading, firmware download failing, chip not ready) loads the stock driver and firmware in the same start, so Wi-Fi is available. The failure is counted; after two in a row, the next boot uses the stock driver and firmware.
- A kernel that rejects the package driver: the stock driver and firmware are loaded in the same start. The rejection is recorded for that kernel and driver, logged, and not counted as a failed start.
- After a firmware update, a guard that runs at the end of every boot restores the package start script, and the package is active from the next restart.
- Compatibility is checked on the radio, not from a list of firmware versions: kernel release 2.6.26.8-rt16, hardware revision below 9, firmware other than the UE Smart Radio firmware (version 10 and later), the stock load script the package was built from, and a recognized start script and connect action. A start script with unrecognized lines is kept in use, with only its load-script calls changed. Verified against twenty firmware images (Logitech 7.4.0 r7790 to 7.7.3 r16676, Community Firmware 8.0.1, 8.5.0, 8.5.3, 9.0.1 and four builds of 9.0.2). Whether a kernel accepts the driver is determined when the driver is loaded.
- At every Wi-Fi start the package load script runs the compatibility checks. If they fail, the stock `/lib/atheros/loadAR6000l.sh` runs unchanged. The reason is logged and written to `/tmp/ar6000.gate`.
- The `/etc/wlan.conf` settings apply on every firmware and with both the package and the stock driver: `--filter=all`, `--power maxperf` and g-only mode are off unless `/etc/wlan.conf` enables them (the Logitech 7.x start script always enabled the first two), and scanning is passive unless `/etc/wlan.conf` sets `activescan=on`.
- `install.sh`: `--uninstall` can be run from the copy on the radio (`/etc/ar6000/install.sh`), which also provides `--check`; checks the chip revision; replaces a package script that was modified after installation only with `--force`; enables the package only after every file is installed and verified; clears the start counter and reports `/etc/ar6000.stock`; checks free space for each file; every step can be repeated after an interruption; documented exit codes.
- `package.ini`, `state.sh` and `MD5SUMS` are used by the UE Smart Radio Toolkit. `install.sh` keeps `package.ini` and `state.sh` in `/etc/ar6000`; `--uninstall` removes them with the rest of `/etc/ar6000`.

## Default Settings Changed from Stock 9.0.2

| Component | Setting | Package Value | Stock 9.0.2 Value |
|---|---|---|---|
| Driver (`ar6000.ko`) | `irqpoll_ms` | `100` (ms) | Not present |
| Driver (`ar6000.ko`) | `connect_ctrl` | `0x20` (follow AP channel switch) | `0x04` (disconnect on channel switch) |
| Driver (`ar6000.ko`) | `nonet_keep_profile` | `0` (stock disconnect behavior) | Stock behavior |
| Driver (`ar6000.ko`) | `targetfail_assert_only` | `1` (only a firmware assert takes the link down) | Not present |
| Driver (`ar6000.ko`) | `hif_mask_wait_dsr` | `1` (unloading waits for the interrupt handler) | Not present |
| Driver (`ar6000.ko`) | `hif_irq_rearm` | `1` (re-arm a missed interrupt only while the interrupt thread is asleep) | Not present |
| Driver (`ar6000.ko`) | `hif_kernel_force` | `-1` (detect the kernel at load) | Not present |
| Driver (`ar6000.ko`) | `node_alloc_sleep` | `0` (stock allocation, no sleeping) | Not present |
| Driver (`ar6000.ko`) | `htc_seek_once` | `0` (stock behavior) | Not present |
| Driver (`ar6000.ko`) | `irqpoll_classify` | `0` (diagnostic counters off) | Not present |
| Driver (`ar6000.ko`) | `join_disc_match` | `1` (only the answer to a join's own disconnect request is hidden) | Not present |
| Driver (`ar6000.ko`) | `associe_custom` | `0` (association elements sent as binary events only) | Not present |
| Load script (`loadAR6000l.sh`) | Scan mode | Passive (`activescan` off unless `/etc/wlan.conf` sets `activescan=on`) | Active scanning |
| Load script (`loadAR6000l.sh`) | Passive dwell | `120` ms per channel | `50` ms per channel |

## Known Issues

- Beacons and probe responses longer than 800 bytes are processed from their first 800 bytes only. A network whose WMM (QoS) element lies beyond that point is joined without WMM; a WPA1-only network whose WPA1 element lies beyond it cannot be joined. Turning off WPS or extra vendor elements on the router's 2.4 GHz band shortens its beacons.
- If two boots in a row are interrupted within 3 minutes of starting (for example, the radio is unplugged twice in quick succession), the third boot uses the stock driver and firmware once. `/tmp/fw_in_use` and the `wlan:` log lines show this. The following boot returns to the package.
- After a firmware update the radio uses the stock Wi-Fi driver for one boot, or for two boots on firmware that does not set the start script aside (Logitech 7.x, Community Firmware 8), before the package is active again. `/tmp/ar6000.guard` and the `wlan: guard:` log lines show the status.
- Reactivation after a firmware update depends on the package block in `/etc/init.d/rcS.local`. If another program rewrites that file without the block, or the file is not executable, the package stays disabled after an update until `install.sh` is run again.
- On Logitech firmware 7.x the rejoin helper detects a join or a disconnect at its next poll, up to 3 seconds later.

## General AR6002 Fixes

These corrections are for faults that do not occur on this radio in normal use: code for modes and commands the radio does not use, conditions that arise only after another failure or under test, and corrections whose effect on this radio has not been determined. They are included so that every identified fault in the code is corrected.

### Wi-Fi Driver (`ar6000.ko`)
- A data synchronization marker that cannot be handed over when its command has gone (no free transmit slot) is sent as soon as one is free instead of being dropped, which left the chip waiting; a send the transport refuses is reported to the caller; resolves a double free on that path (`sync_marker_retry`, 0 disables it; counters `wmi_sync_markers_owed`, `wmi_sync_markers_resent`).
After another failure:
- A receive-underflow or transmit-overflow report from the chip is no longer handled like a firmware crash, which took Wi-Fi down until the driver was loaded again. Only a real firmware assert stops the link.
- When the driver itself stops receiving from the chip (a receive message that stays stuck on the chip), it reports this with its own status and takes the link down.
- Resolves a crash when a transmit to the chip failed after the driver had already stopped its message layer.
- A statistics request (`iwconfig`, `/proc/net/wireless`) to a chip that does not answer returns within one 2-second timeout per call.
- Unloading stops the missed-interrupt poll first and waits until the SDIO interrupt handler has finished, logging a line every 2 seconds while it waits.
- Resolves a double free on an extension event from the chip shorter than its header.

Other conditions:
- The missed-interrupt re-arm runs only while the SDIO interrupt thread is asleep, so it does not race the thread's own re-enable.
- The flag that tells the missed-interrupt poll whether the SDIO interrupt is claimed is read afresh at every test, with memory barriers where the poll and the interrupt mask hand over (a hazard only with more than one processor).
- The SDIO host controller's fields are read by name, from a copy of the kernel's structure whose offsets are checked when the driver is built, and the `mmc_host` fields and private back-pointer are validated before `.irq` is read; a kernel with a different layout fails the build instead of being read wrongly.
- Resolves an uninitialized lookup when the chip reports a signal threshold event (thresholds are not set on this radio).
- Resolves further memory, pointer-order and bounds-checking defects in WMI, HTC and wireless extension handling.

### Wi-Fi Chip Firmware (`athwlan.bin`)
- Power save and WMM: received frames with user priority 3 get the Best Effort access category, as transmitted frames do (only U-APSD power-save delivery uses it); transmitted frames with user priority 3 go to the Best Effort queue instead of Video; a U-APSD service period whose trigger frame was not sent is closed; the earliest U-APSD trigger time is chosen with wrap-safe arithmetic; a channel-operation release with no request outstanding no longer wraps its counter; deleting a WMM traffic stream restores the right access category, leaves a category another stream still uses untouched, and refuses an out-of-range traffic class or stream ID.
- Transmit: a frame is refused, instead of sent on, when its setup finds no node or network entry for encryption, no rate table, or a queue that is not set up; an invalid queue mask no longer continues after its check; the 64-bit timer is read safely across a low-word rollover when timestamping probe responses and in the ad-hoc merge test; stopping an optional-frame exchange returns that exchange's own buffer instead of returning a host buffer twice; transmit buffer endpoint mismatches and premature parking of short non-handshake frames during a WPA 4-way handshake are resolved; a transmit hold-queue flush no longer leaks a buffer when setup refuses a frame; an invalid cipher type no longer stops the chip on an assertion at transmit encapsulation.
- Received frames: a shared-key authentication reply is accepted only while authentication is pending; the element walk of a received probe request stops at the frame's end; a probe request carrying a certain vendor element no longer costs a receive buffer for good; a spectrum-management action frame is sent with the correct element length; a Channel Switch Action frame reported to the host no longer returns its receive buffer to the MAC ring while DMA is still using it; protected QoS group frames read the key ID at the right offset after the QoS control field is stripped; the MIC offset of fragmented legacy TKIP group frames is computed correctly.
- Network table and beacons: a full 8-entry BSS table no longer leads to a NULL pointer dereference and allocation failure; beacon-policy reference counts no longer underflow, and a pending beacon update that completes after a disconnect no longer reads a NULL network entry; roam-table refresh no longer leaks its lock.
- Host (WMI) commands: commands shorter than their structure, or with an out-of-range length or value, are refused or capped instead of being read or written past their end (start scan, set PMKID, add cipher key with a key longer than 32 bytes or an unknown key type, connect with an SSID longer than 32 bytes, extension commands, association information over 240 bytes, retry limits for a traffic class above 3, bad-AP list indexes, roam search intervals over 65 seconds, unknown power modes, a channel-list append to a full 64-entry list, a regulatory-domain table of more than 64 channels); an optional-frame command the firmware does not implement no longer stops the chip; setting channel parameters while connected reports the correct error; the listen interval check is computed in 32 bits; roam-table, wake-on-wireless and channel-list replies stop cleanly when no event buffer is free, and roam-table replies are capped at 5 entries; repeated multicast filter add commands no longer make duplicate entries.
- Bluetooth coexistence: reference counts for scan coexistence and coexistence PS-Polls no longer wrap; a PS-Poll completion with none pending, an ACL-mode protection timeout and a status command with stream type 0 no longer stop the chip on an assertion; the time left in the ACL Wi-Fi slot is compared as a signed value; the host rate mask is converted correctly in both directions.
- Cisco Compatible Extensions (CCX): the fast-roaming (CCKM) MIC is computed with full-width lengths (an RSN element longer than 229 bytes gave a wrong MIC); the neighbor list keeps at most 20 entries and skips short entries; radio-measurement reports are not sent without a free buffer; beacon reports stay within the 500-byte report; beacon-record slots are not overwritten while in use and keep element lengths consistent with what was stored; a frame with no destination is not sent; an off-channel measurement batch ends cleanly.
- Ad-hoc mode: peers are aged out with wrap-safe tick arithmetic; the random BSSID uses the timer's bytes instead of uninitialized memory; the peer queue search tests the queue it examines; a full node table no longer causes a NULL read; a missing network entry when moving to the ad-hoc channel returns an error after its check.
- Wake-on-wireless: a wake pin number above 17 is refused; patterns over 64 bytes are refused; reading its configuration stays within its 256-byte buffer.
- Board data: the board power-table sum is clamped.

### Startup and Network Scripts (`loadAR6000l.sh`, `wpa_action`)
After another failure:
- The automatic fallback tests that the chip came up: the firmware was written, the chip's firmware reported ready, the interface carries the chip's MAC address, and the driver answers a request. Joining a network is not required, so a radio out of range does not fall back.
- BMI write exit codes are checked when loading firmware and initialization data, and the passive-scan configuration is retried once if it fails.

Other conditions:
- The package driver and firmware are used only together, only while `/etc/ar6000.custom` exists, and only on the AR6002 revision 2 the firmware is built for. Any other chip uses the stock driver and firmware.
- Driver parameters are passed only when the driver declares them, so a driver without one of them still loads.
- `wpa_action` verifies that `eth1` (with or without a mapping name in `/etc/network/interfaces`) uses `inet dhcp` before starting `udhcpc`, uses the radio's configured hostname instead of a hardcoded name, and no longer has a shell syntax error in its `DISCONNECTED` branch.
