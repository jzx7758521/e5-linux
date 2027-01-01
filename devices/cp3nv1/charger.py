"""Install the CP3NV1 ETA6937 slave charger adapter.

Round 1 reuses the verified y60 ETA6937 port for the stock slave charger
@0x6a (compatible ``eta,eta6937_chg``, enable GPIO ``chg-enable``, PMIC
syscon ``sprd,ump962x-syscon``). The SGM41513 master charger @0x1a has no
upstream driver yet; it is left as a TODO and no board patch binds it.

The DCP/JEITA policy is still owned by the stock DT and charger-manager. The
cp3nv1 charge-profile.h hooks the battery-info loader but its matcher returns
false for now, so no stock current/voltage region is rewritten yet.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def dcp_charge_policy(source):
    include = '#include "cp3nv1-charge-profile.h"'
    if include not in source:
        anchor = 'int sprd_battery_get_battery_info('
        if source.count(anchor) != 1:
            raise ValueError('Unexpected cp3nv1 battery-info loader')
        source = source.replace(anchor, include + '\n\n' + anchor, 1)
    if 'cp3nv1_dcp_profile(info)' not in source:
        anchor = '\tsprd_battery_parse_step_chg_table(info, battery_np, psy);'
        if source.count(anchor) != 1:
            raise ValueError('Unexpected cp3nv1 parsed battery profile')
        source = source.replace(anchor, anchor +
            '\n\tif (cp3nv1_dcp_profile(info))\n'
            '\t\tdev_info(&psy->dev, "CP3NV1 battery profile matched; stock DCP/JEITA retained\\n");', 1)
    return source


def apply(kernel):
    kernel = Path(kernel)
    dest = kernel / 'drivers/power/supply'
    (dest / 'eta6937-charger.c').write_bytes(
        (HERE / 'eta6937-charger.c').read_bytes())
    (dest / 'power-probe.h').write_bytes(
        (HERE.parent / 'common' / 'power-probe.h').read_bytes())
    (dest / 'cp3nv1-charge-profile.h').write_bytes(
        (HERE / 'charge-profile.h').read_bytes())

    battery = dest / 'sprd_battery_info.c'
    battery.write_text(dcp_charge_policy(battery.read_text(encoding='utf-8')),
                       encoding='utf-8')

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
