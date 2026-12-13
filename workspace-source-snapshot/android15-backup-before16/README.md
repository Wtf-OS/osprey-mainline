# Android 15 — kopia przed migracją na Androida 16

Kopia zweryfikowana SHA256 względem oryginałów: 7739 plików produktu oraz
21 dodatkowych artefaktów. Sumy kontrolne i wynik porządkowania: verified.json.

- osprey-installed-and-images.tar.gz: gotowe obrazy i ZIP-y, kernel,
  zainstalowane pliki systemu/HAL-i, ramdiski oraz metadane buildu.
- mainline-v58/: paczka eksperymentalna v58, rollback ZIP, boot i runtime.tar.
- pre-strict-rollback/: boot i biblioteki sprzed przywrócenia ścisłej obsługi błędów.
- strict-runtime/: aktualne biblioteki, netd, moduły netfilter i obrazy v57/v58.

Usunięto wyłącznie /home/debian/osprey-port/lineage/out. Źródła, historia Git,
ccache, mainline-probe-out i out-mainline-net64 pozostały.

Archiwum można rozpakować w WSL do osobnego katalogu Androida 15:

```sh
mkdir -p ~/osprey-port/android15-restored-product
tar -xzf /mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android15-backup-before16/osprey-installed-and-images.tar.gz -C ~/osprey-port/android15-restored-product
```

Nie rozpakowywać starych plików produktu do out nowej kompilacji Androida 16.
Kopia nie zawiera danych użytkownika z telefonu. Telefon nie był modyfikowany
podczas porządkowania WSL.
