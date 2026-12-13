# Przegląd pozostałych zmian kernela

## Do zachowania

- osprey_defconfig: IKCONFIG_PROC, BLK_CGROUP i DM_VERITY — diagnostyka i zgodność Androida; DM_VERITY nie włącza automatycznie weryfikacji partycji.
- IFA_FLAGS w UAPI/netlink IPv4/IPv6 — poprawny format wyjściowego atrybutu u32 i uwzględnienie miejsca w wiadomości. Nie jest to pełny backport ustawiania rozszerzonych flag adresu.
- xz_wrap.sh: poprawny separator przy pustym LZMA2OPTS; wyłączenie ARM BCJ pozostaje wyborem tej ścieżki kompresji legacy.
- csrUtil.c: dopuszczenie połączenia bez PMF, gdy nie jest wymagane przez AP, a klient go nie włączył; wcześniejszy warunek wymaganego PMF pozostaje.

## Eksperymentalne, wymagają poprawienia przed uznaniem za stabilne

- drivers/usb/gadget/f_fs.c: callback ffs_aio_cancel przyjmuje jeden argument, ale typedef kiocb_cancel_fn w include/linux/aio.h:30 wymaga dwóch. To potwierdzona niezgodność API. Trzeba też skoordynować anulowanie z workerem: cancel pobiera kiocb->private przed eps_lock, a worker zeruje ki_cancel i zwalnia io_data poza tą sekcją. Obecna sekwencja może dopuścić wyścig lifetime; nie przeprowadzono stress testu anulowania/odłączenia. Rozmiary sumy iovec powinny być jawnie związane z długością bufora. Nie uznajemy samego działającego ADB za pełną walidację backportu AIO.
- fs/f2fs/node.c: arbitralne nid <14 nie wynika z pól superbloku ani opisanych rezerwacji tego formatu. Może maskować konflikt formatu/korupcję NAT; nie jest uniwersalną naprawą F2FS.
- fs/f2fs/namei.c: kolizja insert_inode_locked zużywa NID przez alloc_nid_done i ponawia operację bez jawnego limitu. Powtarzające się kolizje mogą wyczerpać dostępne identyfikatory. Brak uzasadnienia, dlaczego poprawny alokator wybiera zajęty inode.

Bieżący telefon korzysta z ext4 dla /data i /cache. Te zmiany F2FS nie tłumaczą lagów aktualnego systemu. Przegląd źródeł, bez nowych testów i bez przebudowy/wgrywania kernela w tej rundzie.

Proponowany zapis: cztery commity konfiguracji/netlink/xz/PMF na lineage-22.1-wtfos; istniejące USB/F2FS jako opisany checkpoint na experimental/osprey-usb-f2fs. Poprzednio zaakceptowane poprawki cgroups i reclaim są już wypchnięte. Publikacja nowych pozostałych zmian została odrzucona przez automatyczną kontrolę, która żąda osobnej zgody na ten zakres i eksperymentalną gałąź.

Oba zakresy opublikowane po osobnej zgodzie użytkownika: lineage-22.1-wtfos=b24144d2, experimental/osprey-usb-f2fs=95d29745. Drzewo kernela jest czyste; aktywna lokalna gałąź zachowuje dotychczasowy komplet eksperymentów telefonu. Nie wgrywano innego kernela.

2026-10-03: FunctionFS poprawiono w commicie 89243bed na experimental/osprey-usb-f2fs. Kernel #24 wgrany, system wstał i USB/ADB wraca po adb root. Szczegóły: usb-aio-fix-20261003/result.md. Poprzednie uwagi o callbacku i własności bufora dotyczą checkpointu 95d29745; pełny stress test anulowania/odłączania nadal nie został wykonany. F2FS pozostaje eksperymentalny.
