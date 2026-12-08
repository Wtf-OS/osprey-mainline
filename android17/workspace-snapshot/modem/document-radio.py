from pathlib import Path
p=Path(__file__).resolve().parent
d=Path.home()/'osprey-port/lineage/device/motorola/msm8916-common/mainline-modem'
f=d/'README.md'
s=f.read_text().replace('This does not implement Android Radio HAL.', 'The radio/ directory implements a basic AIDL V4 HAL using the real AT port.')
s=s.replace('Recovery patch\nextracts mba.mbn.gz and modem.*.gz into /vendor/firmware.', 'The local extraction and packaging tools unpack mba.mbn.gz and modem.*.gz\ninto /vendor/firmware.')
s=s.split('\n## AIDL Radio checkpoint',1)[0]
s += '''
## AIDL Radio checkpoint

`android.hardware.radio-service.osprey` publishes config, modem, sim, network,
data, messaging and voice V4 interfaces for one backend (slot1). Modem revision
and RF power come from actual AT replies; SIM-absent status comes from QMI UIM.
This firmware's
CGMR reply contains the version line without a trailing OK. Revision is read
before publishing services and kept for this service's lifetime.

Read-only NAS QMI queries through /dev/wwan0qmi0 now provide signal strength and
unregistered/searching/denied/unknown network state. The no-SIM phone reports
WCDMA RSSI around -66 dBm and searching. Missing measurements remain unavailable;
QMI Ec/Io is not relabeled as AIDL Ec/No. Registered-SIM and cell/PLMN translation
still returns REQUEST_NOT_SUPPORTED. QMI clients are released on graceful stop.
Signal is refreshed with voice-registration queries until NAS indications are
implemented. A live framework refresh confirmed WCDMA RSSI -67 dBm in
dumpsys telephony.registry.

UIM Get Card Status (0x2f, service 11) confirms one empty slot, no applications
and all provisioning indices unset. Both IRadioSim and IRadioConfig use that
actual reply. Application decoding with a SIM remains unsupported. Invalid
transport replies/client IDs clear the cached connection for the next query;
the probe verified explicit close/reopen and rejects truncated/duplicate TLVs.
v10 also survived a full normal reboot: Android completed boot, the modem and
HAL were running, and both SIM/slot queries returned absent with zero apps.

Other modem/SIM/network/data/voice/messaging operations return explicit
REQUEST_NOT_SUPPORTED responses. This is not a complete telephony implementation;
SIM insertion, calling, SMS and mobile data are not supported by this checkpoint.
The service currently runs as root in the existing permissive bring-up system.
Move it to a proper radio HAL domain and narrow device-node permissions before
production use. EFS writes remain confined to rmtfs's RAM shadow.

Reproduce with android17-port/modem/generate-radio.py and build-radio.sh in WSL.
prepare-radio.py creates the verified live payload and incremental TWRP ZIP.
'''
f.write_text(s)
f=p/'README.md'
s=f.read_text()
start=s.find('## Android Radio integration')
if start<0:
    start=s.index('## Remaining Android integration')
s=s[:start]+'''## Android Radio integration

The radio/ device source implements a basic AIDL V4 HAL. Seven interfaces are
published for slot1/default. Actual AT replies provide modem revision and RF state;
QMI UIM provides SIM-absent state. CGMR has no trailing OK; parse the complete
MPSS version line. Revision is read before Android changes RF power during init.
Selecting backend 0 is a valid no-op because only one backend is exposed.

NAS QMI over /dev/wwan0qmi0 provides signal strength and the modem's actual
unregistered/searching/denied/unknown state. The initial no-SIM probe measured
WCDMA RSSI around -66 dBm. AT network commands returned ERROR. QMI message layouts
follow linux-mobile-broadband/libqmi data/qmi-service-ctl.json and qmi-service-nas.json.
Missing measurements remain unavailable. Registered-SIM/cell/PLMN translation
is not implemented. Graceful service stop releases the allocated NAS client.
Signal refresh currently follows voice-registration queries, not continuous NAS
indications. A live framework refresh confirmed WCDMA RSSI -67 dBm in Android's
telephony registry. The parser probe also checks malformed/truncated TLVs.

UIM Get Card Status (service 11, message 0x2f) confirms one empty slot and no
applications. IRadioSim and IRadioConfig share the parsed result. The probe
verified close/reopen and malformed/truncated/duplicate-TLV rejection. Cached
clients are discarded after transport failure or QMI INVALID_CLIENT_ID so the
next query reconnects. Real modem-restart recovery has not been checked.
Layout: linux-mobile-broadband/libqmi data/qmi-service-uim.json.
v10 was checked after a full normal reboot: boot_completed=1, modem/HAL running,
SIM and slot state absent. A settled framework refresh recorded WCDMA -69 dBm.
The earliest signal query failed while the modem was starting; it works after
startup. No crash-buffer entries were captured.

The shortened gsm.version.baseband property is intentional Android behavior:
GsmCdmaPhone keeps the last PROP_VALUE_MAX/2 (45) characters. The HAL returns the
complete version. There is no property ABI/readout bug or baseband spoof.

Other operations return REQUEST_NOT_SUPPORTED. SIM insertion, mobile data, SMS,
calling and emergency calling are not implemented. The service still uses root
and the existing permissive SELinux setup. A production radio domain and narrower
device-node permissions remain necessary.

`generate-radio.py`, `build-radio.sh` and `prepare-radio.py` reproduce the source,
binary and incremental `osprey-a17-radio-v10.zip`. Use the explicit per-file ADB
destination when updating an existing payload directory: pushing a directory
again nests it beneath the existing directory.

The full System image was not rebuilt. Source integration adds the HAL and
radio-access feature to the next build. Firmware is proprietary and must not
be published as open-source code. Logs and CPU samples are kept in this folder.
'''
f.write_text(s)
