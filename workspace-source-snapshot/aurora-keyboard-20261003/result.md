# Klawiatura w Aurora Store — 2026-10-03

## Wynik

Naprawione i sprawdzone na telefonie. Po otwarciu wyszukiwania Aurory klawiatura AOSP jest widoczna (search.png), IME ma klienta Aurory i aktywną sesję: mBoundToMethod=true, mInputShown=true. ImeTracker zapisuje onShown. Log po poprawce nie zawiera wcześniejszego startInputOrWindowGainedFocus must not return null ani Error in async IMMS call.

Commit 85e3b27e2 w Wtf-OS/android_frameworks_base, gałąź lineage-22.1-wtfos. Zmiana tylko services/core/java/com/android/server/inputmethod/ZeroJankProxy.java.

## Przyczyna i poprawka

Wgrany framework.jar ma android.view.inputmethod.FeatureFlagsImpl.useZeroJankProxy()=false (potwierdzone w DEX). Wgrany services.jar ma wkompilowane bezwarunkowe utworzenie ZeroJankProxy. Klient korzystał z synchronicznego startInputOrWindowGainedFocus, dla którego proxy zwracało null. IME nie miało przypisanego okna ani klienta i odrzucało showSoftInput.

Proxy obsługuje teraz także synchroniczne żądania przez istniejące CompletableFuture/offload. Pozostaje w tej samej kolejce co addClient i zachowuje tożsamość Binder oraz walidację UID/okna/użytkownika wewnętrznej usługi. Konfiguracja sesji jest wspólna dla obu ścieżek; dla asynchronicznej pozostawiono kolejność callback wyniku, potem żądanie sesji. Oryginalne wyjątki są propagowane, przerwanie oczekiwania zachowuje interrupt.

Zbudowano i wgrano tylko services.jar:
9037c87964ab3043e4890a55239b339a8b0f01b9c71537641d610df511e73b8a.
Kopia poprzedniego services.jar: /data/local/tmp/osprey-ime-services-backup-20261003/services.jar.

## Próba wymiany frameworka i cofnięcie

Wcześniej próbowano wyrównać framework.jar do aktualnych flag buildu wraz z pasującymi ART dla całego bootclasspath. Taki framework wymagał klas nieobecnych w obecnych modułach APEX: zygote padało przy preloading SystemServiceRegistry z NoClassDefFoundError. Ten wariant cofnięto; NIE instalować files/ ani instalatora install-incompatible-framework.sh.disabled.

Wszystkie 46 plików framework/ART przywrócono z kopii i sprawdzono SHA-256 (final-art-check.txt). Działający framework.jar nadal ma hash f3504fa0dca33b6115ab925576c3fbaa5af385bf71dc799160fe3707f637a017. Kernel #24 i HAL-e bez zmian. Zgodny telefonowi framework.jar i ART przywrócono także do lokalnych artefaktów generatora; zachowano manifest classpath-before.txt. Generator ma dodatkową ochronę przed automatycznym ładowaniem poprzedniego rozszerzenia podczas jego przebudowy.

## Stan końcowy

sys.boot_completed=1, boot ID 2cbcd45e-604a-4c2c-be4b-7b83419e88a2. Partycja systemowa ext4 read-only. Dane aplikacji i ustawienia klawiatury zachowane. Sprawdzono wysunięcie klawiatury w Aurorze; nie jest to pełna walidacja wszystkich klientów IME. Boot log zawiera osobne aborty gnss@1.0-service — ta poprawka nie rozwiązuje GPS.

Ciągły zapis wznowiony: live-logcat.txt i performance.log, procesy w ../active-capture.json. Surowe logi, DEX, sumy, kopie i screenshot są w tym katalogu.
