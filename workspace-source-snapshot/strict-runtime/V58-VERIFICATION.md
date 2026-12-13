# v58: alarmy transferu i XFRM/IPsec

Wgrano kernel oraz xt_quota2, zachowując boot v57 i wcześniejszy rollback.
Kernel commit: bf7b3b6c6694bf65c8a1653e50c735808a522c5b.
Źródła pakowania: 79bf5db8a46bdc6f870d938b298699fd68cae09d.

## Przyczyny i poprawki

- Brak androidowego xt_quota2: zaimportowano moduł wraz z nagłówkiem z
  [Android Common](https://android.googlesource.com/kernel/common/+/caf46ff7514c908829071c455c887fca6aa5c143/net/netfilter/xt_quota2.c).
  Plik xt_quota2-origin.json zachowuje commit i hashe źródeł.
- XFRM żądał translatora od ARM32 mimo zgodnego wyrównania u64 z ARM64.
  Przeniesiono dwie linie [poprawki upstreamowej](https://git.zx2c4.com/linux-rng/commit/?id=355fbcbdc2539cca7890b0d0914d4ce0f985ad74).

## Wyniki na telefonie

- Świeży boot: boot_completed=1; netd inicjalizuje XfrmController bez błędu.
- bandwidthSetGlobalAlert(2097152): sukces, plik globalAlert istnieje i maleje.
- Testowy licznik quota2 o progu 128 B wyczerpany pakietem UDP po loopback:
  QUOTA_NETLINK_ALERT_OK, wartość licznika 0. Reguła usunięta po teście.
- Android API ipSecAllocateSpi przydzieliło SPI 65537; testowy stan usunięto
  przez ipSecDeleteSecurityAssociation. Oba wywołania zakończone sukcesem.
- Wi-Fi: DHCP i VALIDATED; bufor crashów pusty.
- Nowy boot ma SHA256 3297fba7ae4028de475724fedae37bd584b51edf1755da5ea712264662b5c129.

Logi: v58-boot.log, v58-api-tests.txt, v58-final.txt, v58-quota-tests.txt.
Aktualny testowy kod i cleanup: quota-alert-test.c, test-quota-alert.sh.

Nie sprawdzano tunelu VPN z drugim urządzeniem, szyfrowania ruchu przez VPN
ani długiego obciążenia. SELinux pozostaje permissive. Instalatora ZIP nie
uruchamiano w TWRP; telefon korzysta z tych samych artefaktów co paczka v58.
Nie tworzono nowych repozytoriów GitHub.
