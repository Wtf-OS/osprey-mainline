# Osprey standalone GNSS

The Android 17 device tree builds `android.hardware.gnss-service.osprey`.
It uses the modem's real QMI LOC service (16) through `/dev/wwan0qmi0`,
with a separate client from the radio HAL. No example locations are returned.

Supported: periodic standalone sessions, position reports, satellite status,
and NMEA callbacks. A SIM and a SUPL connection are not required for this mode.
The engine allows locally initiated positioning while a session is running;
network-initiated positioning remains locked. Stopping a session locks the engine.

Assistance, raw measurements, geofencing and batching return unsupported.
This is a bring-up implementation, not GNSS HAL compliance certification.
The framework location switch controls ordinary application requests.

Wire layouts and enum values were checked against the upstream
[libqmi LOC schema](https://github.com/linux-mobile-broadband/libqmi/blob/main/data/qmi-service-loc.json).
The transport validates QMUX lengths, TLV lengths and duplicate fields.
The diagnostic probe reports statuses and counters, not coordinates.

`integrate.py` writes the service into the device tree. `build.sh` builds the HAL
and the framework USB fix. Temporary `loc-probe*` files are exploratory tools,
not service sources or ROM payloads.

## Hardware validation

The modem accepts standalone sessions after unlocking locally initiated positioning.
Two 180-second sessions produced searching status (1) and over 700 NMEA reports
each, but no successful fix (0) or satellites-in-view report. Received sentence
types were GGA, GSA, RMC and VTG. A working position fix is not yet verified.
