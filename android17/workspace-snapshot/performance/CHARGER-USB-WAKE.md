# Charger status wake-up

Motorola's osprey 3.10 device tree wires the FAN5404x STAT output to TLMM GPIO
62, with pull-up and 2 mA drive strength. Its driver requests both-edge IRQs
and enables IRQ wake. The mainline monitor previously only polled every five
seconds and cancelled that work while suspended, without declaring this IRQ.

`charger-usb-wake.patch` adds the wiring and `wakeup-source` to the final osprey
DT, requests the status IRQ, and queues work without accessing I2C in the IRQ
handler. The worker checks the suspend flag under the existing PM mutex.
I2C core owns wake IRQ registration for `I2C_CLIENT_WAKE`; the driver avoids
registering a duplicate wake source and retains its fallback for older DTs.
The first trial failed probe with EEXIST because it duplicated that setup;
the corrected module boots and its charger probe succeeds.

The kernel Image.gz and command line are unchanged. Only the boot DTB and
FAN5404x module changed. Charging remains capped at USB 500 mA, existing
temperature checks and stopping charging during actual suspend are retained.
The phone remains SELinux Enforcing with the system partition read-only.

Corrected installed boot: e200fb142263705b31e32c42f39020a786528e810028a45657302dfe1fc49d79

Installed stripped module: c756aeb7f3bb877db0bb8f1d84d642ef782bc3ebd5d319ab478d3cc9d70ceb02

`charger-usb-wake/second-boot.txt` confirms boot completion, Charging status,
GPIO62 registered as `fan5404x-status`, and device wakeup enabled. Actual
cable insertion from an unplugged suspended state is pending a physical test.
The previous full ROM ZIP has not yet been updated with this trial.
