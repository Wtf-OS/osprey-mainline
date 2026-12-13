# ART extension — 2026-10-03

Poprawiono generator build-phone-art.py. Dex2oat sam dodaje nazwę pierwszego JAR-a rozszerzenia; wcześniejsza nazwa wyjściowa dodawała ją dwukrotnie. Instalator pozostawiał stare rozszerzenie pod właściwą nazwą (29 komponentów zamiast 26).

Nowy generator używa bazowej nazwy boot, sprawdza liczbę komponentów (14 podstawy, 26 rozszerzenia) i pomija istniejące symlinki przy przenoszeniu VDEX. Generator poprawiony lokalnie w workspace.

Zainstalowano wyłącznie trzy poprawione pliki rozszerzenia ART, po sprawdzeniu SHA-256 podstawy i wszystkich 40 JAR-ów bootclasspath. Manifest: hashes.json. Kopia poprzednich plików: /data/local/tmp/osprey-art-extension-backup-20261003 oraz lokalne extension-before.*.

System uruchomiony: sys.boot_completed=1, boot ID 8a3b40fa-f2ef-4492-998c-ee5081a342e6. Mapy zygote potwierdzają użycie poprawionych ART/OAT/VDEX; sumy zgodne. Partycja systemowa ext4 jest read-only. Log startu bez Unexpected component count, Fatal signal i FATAL EXCEPTION.

Kalkulator: trzy uruchomienia po force-stop (COLD procesu, bez czyszczenia cache plików): 1745, 1193, 1209 ms; mediana 1209 ms. Poprzedni pomiar po HIDL: mediana 1546 ms. Różnica około 22%, mała próbka i różny stan cache nie pozwalają przypisać całej różnicy ART. Pomiar warm zapisany w launch-summary.json. Podczas pierwszego cold odczyt około 50 MiB, swap-out 7.68 MiB, bez allocstall.

Ciągły zapis wznowiony: logcat.txt i performance.log; PIDs w ../active-capture.json.

Stary pakiet ART v3 jest nieaktualny: zawiera błędnie nazwane rozszerzenie. Nie należy go ponownie instalować. Nie zmieniano kernela, HIDL ani services.jar w tej rundzie ART.
