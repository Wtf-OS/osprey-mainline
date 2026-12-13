# Lagi po klikaniu — 2026-10-03, 10:47 czasu telefonu

## Główna znaleziona przyczyna: opóźnienie wyszukiwania HAL

W lokalnym `system/libhidl/transport/ServiceManagement.cpp:930-938`, gdy `kEnforceVintfManifest` jest false, każde wywołanie getService wykonuje bezwarunkowe `sleep(1)` przed sprawdzeniem usługi. To celowa heurystyka na wyścig startu usług legacy; nie jest pomiarem czasu pracy GPU.

Log Kalkulatora pokazuje cztery kolejne takie wywołania w RenderThread: 10:47:21.618, 22.627, 23.634, 24.638. Najpierw sprawdzane są nieobecne mapper 4 i 3, potem dostępny mapper/allocator 2. Gralloc2 gotowy o 10:47:25.639. Pierwsza klatka raportuje DequeueBufferDuration=3873598928 ns, czyli 3.874 s. Dialer: 3.977 s; Messaging: 3.952 s. To bardzo silna zgodność między kodem, sekwencją logów i pomiarem bufora; tracing stosów pozwoliłby potwierdzić całą ścieżkę oczekiwania.

LightsService wywołuje ILight::getService przy każdym setLight_native (`frameworks/base/services/core/jni/com_android_server_lights_LightsService.cpp:161-168`). Tą samą ścieżką ponownie płaci sekundę. Po wywołaniach są komunikaty o nieobsługiwanym świetle typu 2 i blokady PowerManager/ActivityManager/InputDispatcher około 0.7–1.1 s. Sam brak światła nie wyjaśnia sekundy: opóźnienie występuje w lookup przed setLight.

## Pozostałe pomiary

Displayed: Calculator 4943 ms, Dialer 5121 ms, Messaging 4872 ms. Displayed może zostać zgłoszone przed faktyczną gotowością pierwszego bufora: w logu są timeouty SurfaceSyncGroup 3000 ms.

Próbki podczas klikania: globalne CPU busy 20.7–57.4%, iowait 0–2%; pamięć pod presją, free około 28–43 MiB, występuje swap oraz direct reclaim. To dodatkowy koszt, ale nie wyjaśnia powtarzalnego czterosekundowego oczekiwania przy pierwszym buforze. Średnia po wszystkich rdzeniach nie wyklucza pełnego zajęcia pojedynczego rdzenia.

W analizowanym oknie nie znaleziono FATAL EXCEPTION, Fatal signal, ANR ani ponownego błędu checksum/read-barrier obrazu ART.

## Następny krok

Naprawić wyszukiwanie HAL na legacy w libhidl, zachowując obsługę wyścigu startu usług, zamiast bezwarunkowej sekundy nawet dla już dostępnej usługi. Zweryfikować start Kalkulatora i działanie HAL po zmianie; nie zmieniać w ciemno samej pracy GPU ani kernela. W tej rundzie tylko analiza — telefon i źródła nie zostały zmienione.
