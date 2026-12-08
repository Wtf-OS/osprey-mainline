# Legacy advertising without repeated SCAN_RSP

The HCI capture contains two CGD1 devices. Each sends service-data advertisements
with UUID FDCD, product ID 12, and a separate local-name scan response. Thousands
of advertisements reached HCI, but each clock supplied only a few scan responses.
The active-scan condition in A17 ScanController discarded subsequent scannable
advertisements without SCAN_RSP, including changes to the binding flag. Qingping
uses BluetoothAdapter.startLeScan and filters those service-data bytes.

The source change exempts legacy scan settings from waiting for a scan response.
Extended active scans retain their previous behavior; passive scans still skip
scan responses. Location/permission checks and client filters remain in place.

The rebuilt signed CAPEX has the same inner manifest, APEX public key and outer
signing certificate as the installed baseline. Of 27 payload files, only
Bluetooth.apk changed. Its native libraries and framework jars are byte-identical.
The APEX build completed its linker, policy and host-verifier validation steps.

Installed CAPEX SHA-256:
`09af5c35df277917fc85233f903913513dc2cf4e457829cf95200afb6f696524`

After the ordinary reboot, the mounted Bluetooth.apk matched the rebuilt APK:
`dcd9b8f2eb9403db532ffbec03c02a4f389a2dacfb5a2f88b2ba6d2ec3726bd6`.
Android completed boot, Bluetooth is ON with zero recorded crashes and SELinux
remains Enforcing. Installation restored the root filesystem and block device
to read-only. The staged product CAPEX was updated; the full ROM ZIP was not.

The post-fix diagnostic receives FDCD advertisements without scan-response data
(name=null), which were absent before the fix. This proves that legacy advertising
can reach the API independently of SCAN_RSP. Complete Qingping discovery/pairing
was confirmed by the user (the clock appeared/connected). Qingping's own log now
repeatedly reports `DiscoverPeripheral: Qingping Alarm Clock` during the scan.
The diagnostic APK was removed and Qingping reopened.
Logs are in the local diagnostics/20261024-bluetooth directory; do not publish
nearby-device captures as source patches.
