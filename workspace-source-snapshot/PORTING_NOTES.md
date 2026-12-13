# Osprey: analiza ROM-u Android 12 i plan LineageOS 22.1

## Wynik w skrócie

Port Androida 15 jest możliwy jako eksperyment, ale nie jest prostą aktualizacją drzewa. Najlepsza baza to zachowane drzewo LineageOS 19.1 (Android 12), vendor blobs z gałęzi 12.0 i kernel MSM8916 3.10.108. Dokładny manifest użyty do zbudowania podanego ZIP-a nie jest znany, ale wszystkie główne źródła dla Osprey są zachowane w repozytoriach chil360.

ROM **nie jest Treble**: `ro.treble.enabled=false`, manifest vendor ma `target-level="legacy"`, fstab nie montuje oddzielnej partycji vendor, a `/vendor` jest linkiem do `/system/vendor`. Obecność HIDL, VINTF i katalogu vendor to częściowy podział usług, nie dowód na Treble.

Największe przeszkody dla Androida 15 to kernel 3.10 z brakującym nowoczesnym eBPF oraz tryb SELinux permissive. Binder działa w obecnym Androidzie 12. Najpierw warto celować w boot → init → ADB; Zygote/SystemUI wymaga dodatkowo adaptacji 32-bitowego runtime'u i starej grafiki.

## Artefakty i ustalenia

- ZIP: `crDroidAndroid-12.0-20220221-osprey-v8.2.zip`; metadane deklarują SDK 31, poprawkę bezpieczeństwa `2022-02-05`, fingerprint Motorola Android 6 jako bazowy oraz obsługę wariantów osprey. `system.new.dat.br` jest Brotli, `system.patch.dat` ma 0 bajtów; instalator zapisuje blokowo partycję `system` oraz osobno `boot.img` i wyciąga firmware z systemu.
- `system` to ext4, 593 920 bloków po 4096 B (2 432 696 320 B), zgodnie z BoardConfig. Nie ma w ZIP osobnego obrazu `vendor` ani wpisu montowania partycji vendor w fstab.
- W `system/build.prop`: Android 12 / SDK 31, produkt `lineage_osprey-userdebug`, ABI `armeabi-v7a,armeabi`, pusta lista ABI64, `ro.zygote=zygote32`, `ro.treble.enabled=false`, `ro.vndk.version=current`. Na żywym urządzeniu ADB potwierdził te same najważniejsze wartości; `ro.vendor.api_level` nie jest ustawione.
- `boot.img`: nagłówek Android boot v0, strona 2048 B, kernel 6 001 952 B, gzip ramdisk 1 393 762 B. Kernel to zImage. Za ramdiskem, pod offsetem 7 399 424 B, znajduje się tablica QCDT v2 z 8 wpisami i DTB. Wpisy obejmują identyfikatory MSM 206/248/249/250 oraz dwa zestawy wariantów płyty; wyodrębnione DTB-y są w `_rom_analysis/dtb/`.
- Ramdisk CPIO zawiera `init`, `second_stage_resources` i `system/etc/ramdisk/build.prop`; fstab jest w `/vendor/etc/fstab.qcom`. Fstab urządzenia wskazuje `/data` jako F2FS, `/cache`, `/persist`, `/fsg` oraz `/firmware`; boot/recovery są partycjami eMMC. Montowanie systemu jest obsługiwane przez rootfs/system-as-root.
- Działające urządzenie raportuje kernel `3.10.108-HybridX-S`, SELinux `Permissive`, platformę `qcom`, SKU `XT1541`. Węzły `/dev/binder`, `/dev/hwbinder`, `/dev/vndbinder` istnieją; `/sys/fs/bpf` nie istnieje.
- VINTF vendor ma `target-level="legacy"`. HAL-e obejmują audio 6.0, Bluetooth 1.0 i audio 2.0, camera provider 2.4 passthrough 32-bit, configstore 1.1, DRM 1.0/1.4, GNSS 1.0, graphics allocator 2.0, composer 2.1, mapper 2.0 passthrough 32-bit, light 2.0, media OMX 1.0, memtrack 1.0, radio 1.1 / OEM hook 1.0, sensors 1.0 passthrough 32-bit, vibrator 1.0 oraz usługi QTI radio/IMS. Pełne manifesty i listy są w `_rom_analysis/device/`.
- Główne moduły grafiki to `gralloc.msm8916.so`, `hwcomposer.msm8916.so`, mapper 2.0 oraz biblioteki Adreno. Kamera używa starego HAL-u `camera.vendor.msm8916.so` i providera 2.4 passthrough. Modem korzysta ze starych usług QTI/HIDL.

## Zachowane źródła i przygotowany układ

W katalogach są sklonowane istniejące drzewa. To użyteczne źródła-dawcy dla Androida 12, nie gotowy port Androida 15:

- `device/motorola/osprey` — chil360, gałąź `lineage-19.1`, commit `cd4ba0dc3c83a497a3e1fc8ff0f0258efb6352ef`.
- `device/motorola/msm8916-common` — chil360, gałąź `lineage-19.1`, commit `11afb61bf709b4e407981250eb57f7ea7b3efe4b`.
- `vendor/motorola/osprey` — wybrane drzewo vendor z `chil360/proprietary_vendor_motorola`, gałąź `12.0`, commit `792ec73afd730579f06f6ecdc9bd65b2f1df7853`; zawiera 125 plików blobów i pliki make.
- `kernel/motorola/msm8916` — chil360, gałąź `12.0`, commit `179c6d91fe849c4d30d4b53bdd16baa82297ec70`.

Drzewo Osprey zawiera `BoardConfig.mk`, `device.mk`, `AndroidProducts.mk`, `lineage_osprey.mk`, skrypty ekstrakcji i listę `proprietary-files.txt`; wspólne drzewo ma `BoardConfigCommon.mk`, fstab/init, sepolicy, manifest i własną listę blobów. Fork LineageOS 19.1 od chil360 zachowuje też manifest `osprey.xml` i instrukcje budowania. Nazwa produktu w ZIP-ie (`lineage_osprey`) pasuje do tego drzewa. To mocna wskazówka, że drzewo Lineage było używane do crDroid, ale bez manifestu buildu nie da się potwierdzić identycznych commitów.

**Uwaga o kernelu w tym workspace:** Windows ma case-insensitive ścieżki. Źródła kernela zawierają 12 par plików różniących się tylko wielkością liter oraz plik `aux.c`, którego nazwa jest zastrzeżona w Windows. Checkout w `kernel/motorola/msm8916` jest przez to niekompletny/nadpisany w tych miejscach i nie nadaje się do kompilacji na tym systemie plików. Do budowania kernela należy sklonować gałąź `12.0` w katalogu Linuxowym WSL (ext4) lub innym case-sensitive FS.

Repozytoria do porównania: [chil360/lineage_osprey](https://github.com/chil360/lineage_osprey), [chil360/device osprey](https://github.com/chil360/android_device_motorola_osprey), [chil360/msm8916-common](https://github.com/chil360/android_device_motorola_msm8916-common), [chil360/kernel](https://github.com/chil360/android_kernel_motorola_msm8916), [chil360/vendor](https://github.com/chil360/proprietary_vendor_motorola), [LineageOS/device osprey](https://github.com/LineageOS/android_device_motorola_osprey), [LineageOS/msm8916-common](https://github.com/LineageOS/android_device_motorola_msm8916-common), [LineageOS/kernel](https://github.com/LineageOS/android_kernel_motorola_msm8916).

## Blokery Androida 15

| Obszar | Stan na Osprey | Ryzyko dla A15 |
|---|---|---|
| Kernel | Linux 3.10.108, działający na obecnym A12 | Bardzo wysokie. Poza wspieraną macierzą kerneli Androida 15; brak współczesnego eBPF i wielu późniejszych interfejsów/configów. Rozważ backporty lub nowszy port kernela; samo zbudowanie starego kernela nie zapewni działania A15. |
| Binder | Trzy węzły binder i trzy domeny działają; defconfig ustawia `CONFIG_ANDROID_BINDER_IPC` i właściwe urządzenia | Średnie/wysokie. Obecny sterownik dowodzi zgodności z A12, nie pełnej zgodności z frameworkiem A15. Audyt ioctl/features będzie potrzebny. Binderfs nie jest wymagany, jeśli statyczne węzły działają. |
| SELinux | Obecnie permissive; donor BoardConfig zawiera `androidboot.selinux=permissive` i `SELINUX_IGNORE_NEVERALLOWS := true` | Krytyczne dla stabilnej/bezpiecznej wersji. Dostosować etykiety i politykę do A15, usuwać wyjątki, przejść na enforcing. |
| BPF | Defconfig ma seccomp filter, ale `CONFIG_BPF_JIT` wyłączony; na działającym systemie brak `/sys/fs/bpf` | Krytyczne dla nowego userspace’u. A15 może wymagać eBPF/map i loadera; sprawdzić dokładne wymagania buildu, dodać backporty albo tymczasowo ograniczyć funkcje (to nie jest rozwiązanie produkcyjne). |
| Grafika | Stare 32-bitowe Adreno/gralloc, HWC 2.1, mapper 2.0 passthrough | Krytyczne dla SystemUI, choć nie dla samego ADB. Ryzyko linkowania vendor blobs i kontraktów SurfaceFlinger; może być potrzebny fallback software rendering dla pierwszych prób. |
| Kamera | Provider 2.4 passthrough i vendor blobsy | Odłożyć. Nie powinna blokować startu init/ADB; łatwo ją pominąć w pierwszym produkcie. |
| RIL | Qualcomm HIDL radio 1.1 + stare QTI HAL-e | Odłożyć. Niepotrzebny dla boot/init/ADB; wyłączyć z początkowego obrazu, jeśli framework się na nim blokuje. |
| Audio | HIDL audio 6.0, stare moduły QCOM/ACDB | Średnie dla funkcji multimediów, niskie dla wczesnego bootu. |
| VNDK/Treble | `ro.treble.enabled=false`, `target-level=legacy`, brak osobnego vendor partition; obecny `/vendor` wbudowany w `/system` | Nie używać GSI jako prostego rozwiązania. Zachować model legacy/system-as-root. Android 15 deprecjonuje VNDK, ale istniejące vendor images z VNDK do 14 nadal mają ścieżkę zgodności; to nie zamienia tego urządzenia w Treble. |
| 32-bit | `armeabi-v7a,armeabi`, `zygote32`, brak ABI64 | Nie jest sam w sobie blokadą: AOSP ma targety 32-bit ARM. Ogranicza wybór blobów/prebuiltów i zwiększa presję pamięciową; nie dodawać arch64 bez 64-bitowych HAL-i i kompletnego portu. |

## Minimalny plan

1. Zachować obecny zestaw jako bazę Androida 12 i najpierw sprawdzić zgodność jego drzewa z ZIP-em oraz urządzeniem (board config, boot image, vendor blob hashes). Nie zmieniać donorów 19.1 w miejscu.
2. Założyć osobny port LineageOS 22.1: przenieść minimalne `BoardConfig`, product makefiles, init/fstab, manifest i sepolicy do targetu A15; utrzymać ABI 32-bit i legacy system-as-root/vendor-in-system. Zaktualizować składnię build systemu i wyciąć niepotrzebne funkcje.
3. Zbudować i testować etapami: **kernel → init → ADB → zygote → SurfaceFlinger/SystemUI**. Najpierw `userdebug`, dostęp po USB/ADB i logcat; nie włączać kamery, RIL ani GPS dopóki GUI nie działa.
4. Równolegle zrobić spike kernela: eBPF/BPF loader, binder ioctls, seccomp, memfd, cgroups, SELinux. Jeżeli A15 zatrzymuje się w init na BPF, ograniczyć tylko eksperymentalne funkcje w obrazie debug lub backportować brakujące kernel API; nie maskować tego jako gotowego portu.
5. Dla SystemUI najpierw ustalić, czy stare HWC/gralloc/Adreno potrafią się uruchomić w A15. Bez działającego kompozytora Zygote/ADB mogą działać, ale UI nie będzie używalne.
6. Dopiero po SystemUI przywracać warstwami audio, Wi-Fi/Bluetooth, GNSS, modem i kamerę; każdą usługę konfrontować z manifestem VINTF oraz logami linker/SELinux.

Cel `kernel boots → init → adb` jest rozsądny do eksperymentu. `zygote` jest kolejnym realnym kamieniem milowym. `SystemUI` zależy przede wszystkim od zgodności renderowania i pamięci; pełny, zgodny Android 15 na kernelu 3.10 to osobny, dużo większy projekt.

## Źródła techniczne

- [AOSP: kernel compatibility matrix](https://source.android.com/docs/core/architecture/kernel/android-common) — dla Androida 15 wymienia wspierane kernele GKI od 5.10 wzwyż.
- [AOSP: eBPF](https://source.android.com/docs/core/architecture/kernel/bpf), [AOSP: Binder IPC](https://source.android.com/docs/core/architecture/hidl/binder-ipc), [AOSP: VNDK deprecation](https://source.android.com/docs/core/architecture/vndk).
- [Android 15 CDD](https://source.android.com/docs/compatibility/15/android-15-cdd) — wymagania SELinux enforcing i ABI; [AOSP: budowanie 32/64-bit](https://source.android.com/docs/setup/create/64-bit-builds).

## Stan prac nad portem 22.1

- Nie ma publicznej gałęzi 22.1 dla tych drzew: upstream Osprey dochodzi do 18.1, a znalezione drzewa chil360 do 19.1. Utworzyłem lokalne gałęzie `android-15-port` w obu drzewach urządzenia, pozostawiając źródła dawcy 19.1 bez zmian.
- `local_manifests/osprey-donor.xml` przypina cztery sprawdzone repozytoria do commitów, z których można odtworzyć zestaw dawcy w checkoutcie LineageOS 22.1. To manifest źródeł bazowych, nie gotowy manifest do skompilowania Androida 15.
- Uzupełniłem `vendor/motorola/msm8916-common`, którego brakowało przez wcześniejszy sparse checkout; teraz workspace ma wspólne i urządzeniowe blobsy.
- Czysty kernel z commitem `179c6d91fe849c4d30d4b53bdd16baa82297ec70` sklonowałem w WSL na ext4 pod `~/osprey-port/kernel/msm8916`. Globalne `core.autocrlf=true` z Windows zamieniło pliki na CRLF; w klonie WSL znormalizowałem tekst do LF.
- `osprey_defconfig` skonfigurował się poprawnie, a `zImage dtbs` zbudował się przez Debian GCC 12. Do build-only kopii kernela zastosowałem równoważne flagi ELF `"ax"`/`"a"` w używanych plikach ARM `.S`, ponieważ GNU assembler 2.44 odrzucał starą składnię `#alloc/#execinstr`. Oryginalne źródła w `kernel/motorola/msm8916` nie zostały zmienione. WSL ma teraz `~/osprey-port/out/kernel/arch/arm/boot/zImage` (6,2 MiB) oraz `msm8916-osprey-p2b.dtb` i `msm8916-osprey-p2bd.dtb`; nie testowałem ich na telefonie.
- Pełna synchronizacja źródeł LineageOS 22.1 w trybie shallow zakończyła się poprawnie w `~/osprey-port/lineage`; checkout zajmuje 118 GB, w tym 27 GB metadanych `.repo`. Lokalny manifest dawcy jest w `.repo/local_manifests/osprey-donor.xml`.
- WSL ma teraz 41 GB wolnego w ext4, a jego VHDX (200,8 GB) leży na `K:`; Windows pokazuje wolne: `C:` 279,6 GB, `D:` 204,4 GB, `K:` 100,5 GB. Limit ext4 to 251 GB. Nie budowałem ROM-u ani nie flashowałem urządzenia; do katalogu `out` brakuje miejsca.
