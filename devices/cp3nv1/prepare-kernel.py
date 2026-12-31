#!/usr/bin/env python3
"""Prepare an independent CP3NV1 (agn2262SG, Unisoc UMS9620) view of the shared baseline.

Round 1 is a probe bring-up. Keep the bootloader-selected original DT/DTBO and
the common UMS9620 display/USB/UFS fixes. No donor touch / charger / PA / audio
board adapter is inherited yet: those ICs are still unidentified from the
stock backup and will be added after on-device probe feedback.
"""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent


def apply(kernel):
    kernel = Path(kernel)
    runpy.run_path(str(HERE.parent / 'm8/prepare-kernel.py'))['apply'](
        kernel, recipient='cp3nv1')
    # UFS storage: stock FDT has ufs@2000000 and the ufs-sprd-qogirn6pro binding.
    runpy.run_path(str(HERE.parent / 'common/ufs.py'))['apply'](kernel)
    runpy.run_path(str(HERE.parent / 'common/display-clock.py'))['apply'](
        kernel, mux_width=4, div_width=4)
    for relative in ('common/display-pipeline.py', 'common/display-dsi-fifo.py',
                     'common/display-bindings.py', 'common/display-resume-planes.py',
                     'common/dwc3-host-policy.py', 'common/dwc3-host-sink.py'):
        runpy.run_path(str(HERE.parent / relative))['apply'](kernel)


if __name__ == '__main__':
    import sys
    apply(sys.argv[1])
