# Porównanie verify / speed — 2026-10-03

Skompilowano com.android.settings i com.android.launcher3 w speed; obie kompilacje Success, status=speed potwierdzony przez dumpsys package dexopt. SystemUI i Kalkulator bez zmian.

Pomiar am start -W, po trzy próby. Ustawienia: COLD procesu; Trebuchet: WARM, ponieważ system odtwarza proces launchera. Pierwsza próba pomiaru launchera z pulpitowego force-stop była nieważna (HOT/UNKNOWN) i nie jest uwzględniana.

| Stan | Ustawienia COLD, mediana ms | Trebuchet WARM, mediana ms |
|---|---:|---:|
| verify przed zmianą | 1365 | 1917 |
| speed po pierwszym ładowaniu | 1908 | 1977 |
| verify po przywróceniu | 1823 | 2200 |

Pierwsza seria po speed miała zimne pliki AOT i start Ustawień 4652 ms; osobno zachowana w after.json. Dla speed w tabeli wykorzystano kolejną serię after-settled.json. Trebuchet w pierwszej serii after.json mieszał COLD/WARM, dlatego tabela wykorzystuje jednorodną serię after-settled.

Nie potwierdzono korzyści speed. Wyniki po cofnięciu nie wróciły do poziomu początkowego, więc nie można przypisać pogorszenia wyłącznie filtrowi: możliwy wpływ cache, pamięci, obciążenia lub temperatury. Mała sekwencyjna próbka, bez czyszczenia cache plików ani kontroli temperatury. Nie uznajemy jej za rozstrzygający benchmark.

Przywrócono verify dla obu aplikacji; obie kompilacje Success. Nie zmieniano konfiguracji ROM-u ani JIT, danych aplikacji, ikon i ustawień użytkownika. Surowe czasy i stany uruchomień są w before.json, after.json, after-settled.json, restored.json oraz plikach pojedynczych prób. Końcowe filtry: dexopt-final.txt.
