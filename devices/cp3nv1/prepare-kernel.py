#!/usr/bin/env python3
"""Prepare an independent CP3NV1 (agn2262SG, Unisoc UMS9620) view of the shared baseline.

Round 1 is a probe bring-up. Keep the bootloader-selected original DT/DTBO and
the common UMS9620 display/USB/UFS fixes. On-device probe already identified
the touch (Chipone TDDI SPI1.0), chargers (sgm41513 @0x1a, eta6937 @0x6a),
PA (aw87xxx @0x58) and battery (4384 mAh / 4.45 V), but their board adapters
(register table / firmware / DAPM route) are still not landed; no donor
charger, touch or PA patch is inherited yet.
"""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent


def apply(kernel):
    kernel = Path(kernel)
    runpy.run_path(str(HERE.parent / 'm8/prepare-kernel.py'))['apply'](
        kernel, recipient='cp3nv1',
        charger_adapter=runpy.run_path(str(HERE / 'charger.py'))['apply'])
    # UFS storage: stock FDT has ufs@2000000 and the ufs-sprd-qogirn6pro binding.
    runpy.run_path(str(HERE.parent / 'common/ufs.py'))['apply'](kernel)
    runpy.run_path(str(HERE.parent / 'common/display-clock.py'))['apply'](
        kernel, mux_width=4, div_width=4)
    for relative in ('common/display-pipeline.py', 'common/display-dsi-fifo.py',
                     'common/display-bindings.py', 'common/display-resume-planes.py',
                     'common/dwc3-host-policy.py', 'common/dwc3-host-sink.py'):
        runpy.run_path(str(HERE.parent / relative))['apply'](kernel)
    # SPRD SPI controller full-duplex/word-delay fix for the Chipone touch
    # bus (same controller/firmware baseline as yuanhang41s).
    runpy.run_path(str(HERE / 'spi.py'))['apply'](kernel)
    # Shared panel lifecycle notifier + touch display header; the Chipone
    # ICNL9916 adapter is built as a module (CONFIG_TOUCHSCREEN_CP3NV1_CHIPONE=m).
    runpy.run_path(str(HERE.parent / 'common/display-touch-events.py'))['apply'](kernel)
    runpy.run_path(str(HERE / 'touch.py'))['apply'](kernel)
    # AW87xxx codec-control registration on the UMP9620 codec card. The
    # speaker machine-hook profile switch (DT ext-pa-info) is not landed yet.
    runpy.run_path(str(HERE / 'audio.py'))['apply'](kernel)


if __name__ == '__main__':
    import sys
    apply(sys.argv[1])
