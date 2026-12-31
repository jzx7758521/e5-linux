"""Install the CP3NV1 ETA6937 slave charger adapter.

Round 1 reuses the verified y60 ETA6937 port for the stock slave charger
@0x6a (compatible ``eta,eta6937_chg``, enable GPIO ``chg-enable``, PMIC
syscon ``sprd,ump962x-syscon``). The SGM41513 master charger @0x1a has no
upstream driver yet; it is left as a TODO and no board patch binds it.

The DCP/JEITA policy is still owned by the stock DT and charger-manager; this
adapter does not rewrite sprd_battery_info.c in the probe round.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def apply(kernel):
    kernel = Path(kernel)
    dest = kernel / 'drivers/power/supply'
    (dest / 'eta6937-charger.c').write_bytes(
        (HERE / 'eta6937-charger.c').read_bytes())
    (dest / 'power-probe.h').write_bytes(
        (HERE.parent / 'common' / 'power-probe.h').read_bytes())
    (dest / 'cp3nv1-charge-profile.h').write_bytes(
        (HERE / 'charge-profile.h').read_bytes())

    for name, marker, addition in (
        ('Kconfig', 'config CHARGER_ETA6937_CP3NV1', '''
config CHARGER_ETA6937_CP3NV1
\ttristate "CP3NV1 Unisoc ETA6937 charger"
\tdepends on I2C && CHARGER_MANAGER && GPIOLIB && OF && REGULATOR && EXTCON
'''),
        ('Makefile', 'CONFIG_CHARGER_ETA6937_CP3NV1',
         '\nobj-$(CONFIG_CHARGER_ETA6937_CP3NV1) += eta6937-charger.o\n'),
    ):
        target = dest / name
        text = target.read_text(encoding='utf-8')
        if marker not in text:
            target.write_text(text + addition, encoding='utf-8')
