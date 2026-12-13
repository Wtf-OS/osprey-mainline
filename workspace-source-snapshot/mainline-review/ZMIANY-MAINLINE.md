> Aktualizacja: [usunięte obejścia i oczyszczone helpery](POPRAWKI.md).
> Poniższe zestawienie dokumentuje wcześniejszy checkpoint.

# Zmiany mainline do przejrzenia

Stan publikacji: pięć istniejących repozytoriów Wtf-OS już otrzymało gałąź
`lineage-22.1-mainline`: device/osprey, msm8916-common, frameworks/base,
system/libhidl i hardware/interfaces. Dwa z nich (frameworks/base i libhidl)
nie miały nowych zmian w tym checkpointcie — opublikowano nową gałąź.
Dziesięć nowych repozytoriów nie zostało utworzonych ani wypchniętych.

Kernel 3.10 pozostaje bez zmian na `experimental/osprey-usb-f2fs`.
Ten checkpoint zapisuje istniejące zmiany; samo commitowanie nie zmienia
działania telefonu ani nie dodaje nowej funkcjonalności.

## Commity komponentów

Kliknięcie statusu otwiera pełny diff danego commita.

| Komponent | Zakres | Commit | Status / diff |
|---|---|---|---|
| Kernel Linux 7.0 | 28 plików, +4658/−10 | `5e12a900` | [Lokalnie; czeka na zgodę](01-Kernel-Linux-7.0.patch) |
| Device osprey | 4 plików, +18/−0 | `e6465df1` | [Wypchnięte](02-Device-osprey.patch) |
| msm8916-common | 4 plików, +754/−2 | `d8b3f2ee` | [Wypchnięte](03-msm8916-common.patch) |
| Mesa | 1 plików, +7/−0 | `b06f7d4f` | [Lokalnie; czeka na zgodę](04-Mesa.patch) |
| minigbm | 5 plików, +24/−8 | `3c2309eb` | [Lokalnie; czeka na zgodę](05-minigbm.patch) |
| drm_hwcomposer | 1 plików, +1/−1 | `ca10cbbe` | [Lokalnie; czeka na zgodę](06-drm_hwcomposer.patch) |
| LMKD | 1 plików, +4/−16 | `ebd6064d` | [Lokalnie; czeka na zgodę](07-LMKD.patch) |
| Wi-Fi HAL | 1 plików, +13/−0 | `03ef3162` | [Lokalnie; czeka na zgodę](08-Wi-Fi-HAL.patch) |
| Bluetooth HAL | 1 plików, +2/−2 | `121376f9` | [Wypchnięte](09-Bluetooth-HAL.patch) |
| libcamera | 29 plików, +809/−78 | `377115ef` | [Lokalnie; czeka na zgodę](10-libcamera.patch) |
| libcutils: mainline | 1 plików, +2/−1 | `29f1ceb7` | [Lokalnie; czeka na zgodę](11-libcutils.patch) |
| Runtime: odziedziczony compat | 3 plików, +36/−20 | `117788d1` | [Lokalnie; czeka na zgodę](12-Runtime.patch) |
| netd: odziedziczony compat | 3 plików, +9/−17 | `4316fe78` | [Lokalnie; czeka na zgodę](13-netd.patch) |

## Co robią poprawki

**Kernel Linux 7.0:** DTS osprey, panel i jasność, CAMSS i sensory obu kamer, autofocus, flash, ładowarka, USB oraz konfiguracje audio/netfilter.

**Device osprey:** Nakładka wyłącza automatyczną migrację zapisanych sieci WPA2 do niewspieranego WPA3. Sieci WPA3-only nadal nie działają.

**msm8916-common:** Natywne audio, obsługa backlight w HAL i standardowy NetworkStack zamiast InProcessNetworkStack.

**Mesa:** Utrzymanie typów GLSL do zakończenia wątków kompilacji shaderów; poprawka crasha.

**minigbm:** Zachowanie kanału alfa dla natywnego DRM, obsługa simpledrm, inicjalizacja alokatora i uniknięcie podwójnego zwalniania bufora.

**drm_hwcomposer:** Odczyt formatu bufora z legacy gralloc zamiast zapytania DRM; istotne dla poprawnej kompozycji tapety.

**LMKD:** Stała pojemność tablicy epoll zamiast podatnego na błędy licznika; memevent wyłączony przy use_psi=false.

**Wi-Fi HAL:** Pomijanie downstreamowego przełączania firmware wyłącznie po wykryciu sterownika wcn36xx.

**Bluetooth HAL:** Odblokowanie rfkill przed HCI_USER; stary porządek był odrzucany przez Linux.

**libcamera:** Eksperymentalny Android Camera HAL, software ISP, kolory, odszumianie, autofocus, flash, dwie kamery i video.

**libcutils: mainline:** Memfd dla komunikacji HAL wyłącznie po ustawieniu debug.mainline.allow_memfd.

**Runtime: odziedziczony compat:** Fallback do cpuacct v1, ignorowanie błędu tworzenia process group i zamiana fatalnego RefBase na warning. To stare obejścia, nie nowe poprawki mainline.

**netd: odziedziczony compat:** Brak wyjścia po awarii BandwidthController, pomijanie BPF bez cgroup v2 i brak restartowania zygote po restarcie netd. To stare obejścia.

## Skrypty: osobne repozytorium osprey-mainline

To szeroki checkpoint historii eksperymentów, nie tylko dwóch ostatnich poprawek:
559 plików w pierwszym commicie (około 2,3 MB, 68 tys. linii), potem helper
publikacji. Są tu skrypty budowania, pakowania i diagnozy, patche, konfiguracje
oraz dokumentacja. Część helperów dotyczy dawnych lub porzuconych prób.

- [Lista wszystkich plików](scripts-files.txt)
- [Diff pierwszego checkpointu](scripts-initial.patch)
- [Diff helpera publikacji](scripts-publishing.patch)

Aktualne poprawki ADB/Wi-Fi są m.in. w `adb-cmd.sh`, `prepare-android.py`,
`start-native-graphics.sh`, `persist-wifi-compat.py` i `package-permanent.py`.
Nie ma w tym repo obrazów boot/system, APK, bibliotek binarnych, logów telefonu
ani kopii zapasowych. Lokalny przegląd osadzonych kluczy i literalnych haseł
nie znalazł trafień; nie jest to pełny audyt bezpieczeństwa.

## Fragmenty wymagające decyzji przed publikacją

1. **Runtime compat:** `createProcessGroup()` może zwrócić sukces mimo błędu;
   `sp_report_stack_pointer()` ostrzega zamiast przerwać proces. Zachowaliśmy
   te istniejące obejścia w osobnym commicie. Ich dalsza potrzeba na mainline
   nie została teraz potwierdzona i mogą ukrywać inne błędy.
2. **netd compat:** kontynuowanie po błędzie kontroli pasma i pomijanie BPF może
   pozostawić niepełne rozliczanie ruchu lub egzekwowanie limitów. To również
   odziedziczony checkpoint, nie deklaracja kompletnego rozwiązania dla Linux 7.
3. **Aparat i kernel:** sensory/ISP/ładowarka są eksperymentalne. Commit utrwala
   obecne działające elementy, ale nie gwarantuje jakości zdjęć, video ani
   gotowości do codziennego używania.
4. **Wi-Fi:** obejście zachowuje WPA2 dla sieci przejściowych; nie dodaje PMF/WPA3.
5. **Helpery:** zawierają narzędzia do flashowania i dawnych prób. Publikacja kodu
   nie oznacza, że należy uruchamiać każdy skrypt po kolei.

Na tym etapie tylko odczytano commity i wyeksportowano diffy. Nie wykonano
dodatkowego buildu, testów urządzenia, flashowania ani zmian logiki programu.
