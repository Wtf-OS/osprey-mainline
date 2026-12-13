# v57: weryfikacja na osprey

Przebudowane libprocessgroup.so, libutils.so i netd uruchomiono przez bind mounts
przed init second_stage. Bez obejść błędów BPF/pasma i processgroup/RefBase.

- Świeży reboot + fastboot continue: Android sys.boot_completed=1.
- xt_policy/xt_u32 ładowane przed netd; netd PID 424 uruchomił BPF i BandwidthController.
- Wi-Fi: DHCP 192.168.1.86, połączenie WPA2, VALIDATED.
- Ustawienia i Kalkulator: activity start Status: ok.
- Bufor logcat crash pusty po tych próbach.
- SHA nowych bibliotek i netd zgodne z buildem; boot zgodny z paczką v57.
- ZIP skopiowany i SHA sprawdzony w /data/media/0/Download.

Limity: xt_quota2/globalAlert i XFRM/IPsec nadal zgłaszają błędy; nie sprawdzano
VPN, limitów transferu ani długiego obciążenia. SELinux nadal permissive.
Instalatora ZIP w TWRP nie uruchamiano; sprawdzono jego boot i runtime na urządzeniu.
Poprzedni boot i biblioteki zachowane w /data/strict-runtime oraz lokalnym rollback/.

Logi: boot-verified.log, netd-state.txt, connectivity.txt, calculator-check.txt,
final-state.txt. Konfiguracja kernela c8b6082a, czyste źródła a48ab9c9.
