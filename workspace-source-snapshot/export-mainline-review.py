from pathlib import Path
import json, subprocess

root = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage = root/'mainline-probe'
out = root/'mainline-review'
out.mkdir(exist_ok=True)
entries = json.loads((stage/'mainline-commits.json').read_text())
descriptions = [
    ('Kernel Linux 7.0', 'DTS osprey, panel i jasność, CAMSS i sensory obu kamer, autofocus, flash, ładowarka, USB oraz konfiguracje audio/netfilter.'),
    ('Device osprey', 'Nakładka wyłącza automatyczną migrację zapisanych sieci WPA2 do niewspieranego WPA3. Sieci WPA3-only nadal nie działają.'),
    ('msm8916-common', 'Natywne audio, obsługa backlight w HAL i standardowy NetworkStack zamiast InProcessNetworkStack.'),
    ('Mesa', 'Utrzymanie typów GLSL do zakończenia wątków kompilacji shaderów; poprawka crasha.'),
    ('minigbm', 'Zachowanie kanału alfa dla natywnego DRM, obsługa simpledrm, inicjalizacja alokatora i uniknięcie podwójnego zwalniania bufora.'),
    ('drm_hwcomposer', 'Odczyt formatu bufora z legacy gralloc zamiast zapytania DRM; istotne dla poprawnej kompozycji tapety.'),
    ('LMKD', 'Stała pojemność tablicy epoll zamiast podatnego na błędy licznika; memevent wyłączony przy use_psi=false.'),
    ('Wi-Fi HAL', 'Pomijanie downstreamowego przełączania firmware wyłącznie po wykryciu sterownika wcn36xx.'),
    ('Bluetooth HAL', 'Odblokowanie rfkill przed HCI_USER; stary porządek był odrzucany przez Linux.'),
    ('libcamera', 'Eksperymentalny Android Camera HAL, software ISP, kolory, odszumianie, autofocus, flash, dwie kamery i video.'),
    ('libcutils: mainline', 'Memfd dla komunikacji HAL wyłącznie po ustawieniu debug.mainline.allow_memfd.'),
    ('Runtime: odziedziczony compat', 'Fallback do cpuacct v1, ignorowanie błędu tworzenia process group i zamiana fatalnego RefBase na warning. To stare obejścia, nie nowe poprawki mainline.'),
    ('netd: odziedziczony compat', 'Brak wyjścia po awarii BandwidthController, pomijanie BPF bez cgroup v2 i brak restartowania zygote po restarcie netd. To stare obejścia.'),
]
published = {x['path'] for x in json.loads((stage/'mainline-published.json').read_text())}
rows=[]
for i,(entry,(name,description)) in enumerate(zip(entries,descriptions),1):
    patch_name=f'{i:02d}-{name.split(":")[0].replace(" ","-").replace("/","-")}.patch'
    command=['git','-C',entry['path'],'show','--format=fuller','--stat','--patch','--no-ext-diff',entry['commit']]
    patch=subprocess.check_output(command)
    (out/patch_name).write_bytes(patch)
    stat=subprocess.check_output(['git','-C',entry['path'],'show','--format=','--numstat',entry['commit']],text=True)
    changes=[line.split('\t',2) for line in stat.splitlines()]
    added=sum(int(x[0]) for x in changes); removed=sum(int(x[1]) for x in changes)
    status='Wypchnięte' if entry['path'] in published else 'Lokalnie; czeka na zgodę'
    rows.append(f'| {name} | {len(changes)} plików, +{added}/−{removed} | `{entry["commit"][:8]}` | [{status}]({patch_name}) |')
    (out/f'{i:02d}-opis.md').write_text(f'# {name}\n\n{description}\n\nDokładny diff: [{patch_name}]({patch_name}).\n',encoding='utf-8')

source_commits=subprocess.check_output(['git','-C',str(stage),'log','--reverse','--format=%H'],text=True).splitlines()
for i,sha in enumerate(source_commits):
    (out/('scripts-initial.patch' if i==0 else 'scripts-publishing.patch')).write_bytes(subprocess.check_output(['git','-C',str(stage),'show','--format=fuller','--stat','--patch',sha]))
files=subprocess.check_output(['git','-C',str(stage),'ls-files'],text=True)
(out/'scripts-files.txt').write_text(files)
text='''# Zmiany mainline do przejrzenia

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
'''+ '\n'.join(rows)+'''

## Co robią poprawki

'''+ '\n\n'.join(f'**{name}:** {description}' for name,description in descriptions)+'''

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
'''
(out/'ZMIANY-MAINLINE.md').write_text(text,encoding='utf-8')
print(out/'ZMIANY-MAINLINE.md')
