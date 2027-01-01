"""Stage the CP3NV1 Chipone ICNL9916 SPI touch adapter skeleton.

The stock touch node is ``/soc/ap-apb/spi@70000/chipone_tddi@0`` with
compatible ``chipone-tddi`` (SPI CS0, 1080x2408, IRQ GPIO13 / reset GPIO14
on the main GPIO controller). The driver core is the community Motorola
``chipone_tddi_mmi`` port shared with yuanhang41s; only the board-specific
config (firmware name, chip label) and Kconfig symbol are renamed here.

Round 1 keeps CONFIG_TOUCHSCREEN_CP3NV1_CHIPONE off: the ICNL9916 HWID/FWID
table, panel firmware OTA and the panel-select simplification are still
pending. The source package is staged so the probe build only has to copy
files and register the Makefile/Kconfig entries.
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent


def apply(kernel):
    kernel = Path(kernel)
    source = HERE / 'chipone'
    dest = kernel / 'drivers/input/touchscreen/cp3nv1-chipone'
    for item in source.rglob('*'):
        if item.is_file() and (item.suffix in ('.c', '.h') or item.name == 'Makefile'):
            target = dest / item.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(item.read_bytes())

    for name, marker, addition in (
        ('drivers/input/touchscreen/Makefile', 'CONFIG_TOUCHSCREEN_CP3NV1_CHIPONE',
         'obj-$(CONFIG_TOUCHSCREEN_CP3NV1_CHIPONE) += cp3nv1-chipone/\n'),
        ('drivers/input/touchscreen/Kconfig', 'config TOUCHSCREEN_CP3NV1_CHIPONE',
         'config TOUCHSCREEN_CP3NV1_CHIPONE\n'
         '\ttristate "CP3NV1 Chipone ICNL9916 SPI RAM touchscreen"\n'
         '\tdepends on SPI && GPIOLIB && DRM_SPRD_DPU0\n'),
    ):
        path = kernel / name
        text = path.read_text(encoding='utf-8')
        if marker not in text:
            path.write_text(text + '\n' + addition, encoding='utf-8')


if __name__ == '__main__':
    import sys
    apply(sys.argv[1])
