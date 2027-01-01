"""Install the CP3NV1 ETA6937 slave charger adapter and stage the SGM41513 master.

Round 1 reuses the verified y60 ETA6937 port for the stock slave charger
@0x6a (compatible ``eta,eta6937_chg``, enable GPIO ``chg-enable``, PMIC
syscon ``sprd,ump962x-syscon``).

The SGM41513 master charger @0x1a takes route B: reuse the baseline
bq2560x framework with an SGM variant. This round only stages the variant
sources (REG0B identify dispatch, segmented ICHG/ITERM tables) and registers
the bq2560x Kconfig/Makefile symbol; the driver stays off
(``CONFIG_CHARGER_BQ2560X_SPRD=n``). Baseline API alignment (probe signature,
fwnode/irq plumbing) and the body-level identify/current/voltage replacements
land in the binding round, after the on-device REG0B PN and current tables are
confirmed.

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


def stage_sgm_master(dest):
    """Stage the route-B SGM41513 variant sources; do not reference them yet.

    The identify dispatch and segmented encoding tables are copied verbatim
    into the baseline bq2560x source folder. The baseline body still owns the
    probe/identify/current/voltage paths; none of those are rewritten here.
    """
    staged = {
        'sgm-charge-current.h': 'cp3nv1-sgm-charge-current.h',
        'sgm-variants.h': 'cp3nv1-sgm-variants.h',
        'sgm-identify.c': 'cp3nv1-sgm-identify.c',
    }
    for source, target in staged.items():
        (dest / target).write_bytes((HERE / source).read_bytes())

    for name, marker, addition in (
        ('Kconfig', 'config CHARGER_BQ2560X_SPRD', '''
config CHARGER_BQ2560X_SPRD
\ttristate "Unisoc BQ2560x charger (CP3NV1 SGM41513 variant)"
\tdepends on I2C && CHARGER_MANAGER && GPIOLIB
'''),
        ('Makefile', 'CONFIG_CHARGER_BQ2560X_SPRD',
         '\nobj-$(CONFIG_CHARGER_BQ2560X_SPRD) += bq2560x-charger.o\n'),
    ):
        target = dest / name
        text = target.read_text(encoding='utf-8')
        if marker not in text:
            target.write_text(text + addition, encoding='utf-8')


def apply(kernel):
    kernel = Path(kernel)
    dest = kernel / 'drivers/power/supply'
    (dest / 'eta6937-charger.c').write_bytes(
        (HERE / 'eta6937-charger.c').read_bytes())
    (dest / 'power-probe.h').write_bytes(
        (HERE.parent / 'common' / 'power-probe.h').read_bytes())
    (dest / 'cp3nv1-charge-profile.h').write_bytes(
        (HERE / 'charge-profile.h').read_bytes())
    stage_sgm_master(dest)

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
