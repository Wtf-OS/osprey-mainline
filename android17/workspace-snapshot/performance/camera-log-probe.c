#include <stdlib.h>
#include <unistd.h>
#include <grp.h>

int main(void) {
    gid_t groups[] = {1047, 1006, 1003};
    if (setgroups(3, groups) || setgid(1047) || setuid(1047)) return 1;
    if (setenv("LIBCAMERA_LOG_LEVELS", "*:DEBUG", 1)) return 1;
    execl("/system/bin/runcon", "runcon", "u:r:hal_camera_default:s0",
          "/vendor/bin/hw/android.hardware.camera.provider@2.4-service", NULL);
    return 1;
}
