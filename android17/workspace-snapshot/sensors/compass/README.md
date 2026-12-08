# Legacy compass on mainline

AK09912 supplies real magnetic-field events through the existing IIO HAL.
Android also exposes a geomagnetic rotation vector. Sensor Test's compass uses
TYPE_ORIENTATION, which AOSP previously registered only with a gyroscope.

OrientationSensor now accepts the existing fusion mode. SensorService registers
it with FUSION_NOGYRO when accelerometer and magnetometer are present and neither
gyroscope variant is present. Existing gyroscope devices retain FUSION_9AXIS.
An existing hardware orientation sensor prevents adding a duplicate fallback.

The libsensorservice build succeeded and was installed atomically on the phone.
After reboot, CompassSensorActivity registered TYPE_ORIENTATION and received
azimuth and tilt events; the no-gyro fusion reported a valid estimate.

Magnetic calibration remains unimplemented in the HAL. This fallback reports
UNRELIABLE accuracy instead of claiming calibrated heading accuracy. It does not
advertise a gyroscope or provide synthetic sensor samples.
