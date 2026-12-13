# USB/ADB FunctionFS — 2026-10-03

Commit 89243bed, opublikowany w Wtf-OS/android_kernel_motorola_msm8916 na experimental/osprey-usb-f2fs. Zmieniono wyłącznie drivers/usb/gadget/f_fs.c; F2FS pozostaje bez zmian.

Callback anulowania dostosowany do dwóch argumentów AIO tego kernela. Bufor jest własnością kiocb i zwalnia go destructor dopiero po oddaniu referencji completion/cancel. Callback czeka na zakończenie dostępu workera do pamięci użytkownika, wypełnia io_event i oddaje referencję dodawaną przez core AIO. Worker nie nadpisuje KIOCB_CANCELLED. Synchroniczne readv/writev nie rejestrują callbacku dla NULL ki_ctx. Dodano ograniczenia długości transferu i poprawiono alokację request pod spinlockiem na GFP_ATOMIC.

Kernel skompilowany poprawnie (usb-aio-fix-build-20261003.log). boot-usb-aio.img zawiera ramdisk i DTB z kopii aktualnej partycji telefonu; wymieniono wyłącznie kernel. SHA-256 nowego obrazu i odczytu partycji po zapisie: 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969.

Backup boot-before.img (także /data/local/tmp/boot-before-usb-aio-20261003.img): 915297bd506278ef402c56733c2e8ffeba797ca0f33fbca7b4a0d22b76aadf64.

Telefon uruchomiony na kernelu #24, boot ID 54cca1db-ea95-47fb-b6c2-10e7cd39ef1c, sys.boot_completed=1. USB/ADB wróciło jako device po restarcie systemu i po adb root; shell ma uid=0. Logi tego startu bez FATAL EXCEPTION, Fatal signal, BUG, panic i sleeping function called. To potwierdzenie działania po wdrożeniu, nie stress test odłączania/anulowania ani dowód usunięcia wszystkich możliwych wyścigów.

Ciągłe logi: logcat.txt, performance.log; konfiguracja procesów ../active-capture.json. ART/HIDL/services.jar zachowane.
