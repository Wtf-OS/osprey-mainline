# Poprawki po przeglądzie

Aktualizacja v58: alarmy transferu i XFRM naprawione i sprawdzone na telefonie.
[Wyniki i zakres testów](../strict-runtime/V58-VERIFICATION.md),
[diff kernela](quota-ipsec.patch). Opis ograniczeń v57 poniżej jest historyczny.

## Runtime i netd

Przywrócono upstreamowe zgłaszanie błędów processgroup, fatalną kontrolę
RefBase, konfigurację cgroup v2, wymaganie poprawnej inicjalizacji BPF i kontroli
pasma oraz zależność restartu zygote od netd. Usunięto oba odziedziczone obejścia.
Opt-in memfd dla mainline pozostał.

- `dbc9949d` — fix(mainline): restore runtime error handling
- `d80b1203` — fix(mainline): require BPF and bandwidth setup

- [Dokładny diff runtime](runtime-strict.patch)
- [Dokładny diff netd](netd-strict.patch)

## Helpery do publikacji

Nowe lokalne repozytorium `mainline-source` ma 40 plików i około 2 tysiące linii.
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

Aparat zachowany, kernel 3.10 niezmieniony. Przebudowano libprocessgroup,
libutils i netd, wgrano je przed drugim etapem init i sprawdzono świeży restart.
Android zgłasza boot_completed=1, Ustawienia i Kalkulator otwierają się,
Wi-Fi uzyskało DHCP i VALIDATED. Hashe działających binariów odpowiadają buildowi.

Usunięcie obejść ujawniło brak xt_policy i xt_u32. Dołożono moduły i ich
ładowanie przed netd; inicjalizacja BPF i BandwidthController teraz przechodzi.
Konfiguracja kernela: `c8b6082a`, loader/pakowanie: `a48ab9c9`.
[Diff kernela](netd-kernel.patch). Gotowa paczka v57 zawiera te same artefakty
co sprawdzony telefon; samego instalatora TWRP w tej próbie nie uruchamiano.

Globalny alarm transferu nadal zgłasza brak xt_quota2, XFRM/IPsec zgłasza
błąd konfiguracji. Limitów danych i VPN nie zweryfikowano. SELinux permissive.
Nie utworzono nowych repozytoriów GitHub ani nie wykonano dalszego pushu.
