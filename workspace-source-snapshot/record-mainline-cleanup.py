from pathlib import Path
import json, subprocess
root = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage = root/'mainline-probe'
review = root/'mainline-review'
items=json.loads((stage/'mainline-commits.json').read_text())
new=[]
for path,filename in [('system/core','runtime-strict.patch'),('system/netd','netd-strict.patch')]:
    repo='/home/debian/osprey-port/lineage/'+path
    sha=subprocess.check_output(['git','-C',repo,'rev-parse','HEAD'],text=True).strip()
    subject=subprocess.check_output(['git','-C',repo,'log','-1','--format=%s'],text=True).strip()
    if not any(x['commit']==sha for x in items):
        items.append({'path':repo,'branch':'lineage-22.1-mainline','commit':sha,'subject':subject})
    (review/filename).write_bytes(subprocess.check_output(['git','-C',repo,'show','--format=fuller','--stat','--patch',sha]))
    new.append(f'- `{sha[:8]}` — {subject}')
(stage/'mainline-commits.json').write_text(json.dumps(items,indent=2)+'\n')
source=root/'mainline-source'
(review/'curated-sources.patch').write_bytes(subprocess.check_output(['git','-C',str(source),'show','--format=fuller','--stat','--patch','HEAD']))
(review/'curated-source-files.txt').write_text(subprocess.check_output(['git','-C',str(source),'ls-files'],text=True))
(review/'POPRAWKI.md').write_text('''# Poprawki po przeglądzie

## Runtime i netd

Przywrócono upstreamowe zgłaszanie błędów processgroup, fatalną kontrolę
RefBase, konfigurację cgroup v2, wymaganie poprawnej inicjalizacji BPF i kontroli
pasma oraz zależność restartu zygote od netd. Usunięto oba odziedziczone obejścia.
Opt-in memfd dla mainline pozostał.

'''+ '\n'.join(new)+'''

- [Dokładny diff runtime](runtime-strict.patch)
- [Dokładny diff netd](netd-strict.patch)

## Helpery do publikacji

Nowe lokalne repozytorium `mainline-source` ma 39 plików i około 2 tysiące linii.
Zawiera aktualne pakowanie/ramdisk i potrzebne źródła runtime. Stare skrypty
flashujące, modyfikatory źródeł, benchmarki i dawne próby nie są w jego historii.
Oryginalne archiwum mainline-probe pozostaje lokalnie. Plan publikacji
`Wtf-OS/osprey-mainline` wskazuje teraz ten oczyszczony katalog.

- [Lista plików](curated-source-files.txt)
- [Dokładny diff nowego repo](curated-sources.patch)

Generowanie TWRP ZIP-a nadal zawiera instalator — to potrzebna część paczki.
Skrypty wymagają istniejących skompilowanych artefaktów i lokalnej konfiguracji;
nie są kompletnym systemem budowania ROM-u od zera.

## Stan

Aparat i kernel zachowane. Kernel 3.10 niezmieniony. Nie utworzono nowych
repozytoriów GitHub i nie wykonano dalszego pushu. Poprawki są zacommitowane
lokalnie; nie były przebudowane ani wgrane na telefon. Telefon nadal używa
poprzednich binariów. Przywrócone błędy mogą ujawnić problemy wcześniej ukrywane;
do oceny bootowania potrzebny będzie osobny build i wdrożenie.
''',encoding='utf-8')
old=review/'ZMIANY-MAINLINE.md'
text=old.read_text()
if 'POPRAWKI.md' not in text:
    old.write_text('> Aktualizacja: [usunięte obejścia i oczyszczone helpery](POPRAWKI.md).\n> Poniższe zestawienie dokumentuje wcześniejszy checkpoint.\n\n'+text)
subprocess.run(['git','-C',str(stage),'add','--','publish-mainline.py','mainline-commits.json'],check=True)
subprocess.run(['git','-C',str(stage),'commit','-m','chore(mainline): record strict runtime and clean sources'],check=True)
print(review/'POPRAWKI.md')
