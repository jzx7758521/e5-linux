#!/usr/bin/env python3
"""Stage shared handheld features with the CP3NV1 identity; board adapters deferred.

Round-1 bring-up skeleton. The charger (SGM41513 @0x1a + ETA6937 @0x6a),
Chipone ICNL9916 touch and AW87xxx PA register through the kernel prepare-kernel
view; their register tables, firmware, DAPM routes and machine-hook profile
switch are not landed yet. This stager only installs the shared userspace
identity, radio/battery guards, common UI and NV helpers; all CP3NV1-specific
audio/touch/BT/LED branches stay out until the on-device calibration closes.
"""
import json
import os
from pathlib import Path
import runpy

TOP = Path(__file__).resolve().parents[2]


def early_module_order(kernel, release):
    """Expand the probe order with the common base list, swapping this board's silicon."""
    top = Path(__file__).resolve().parents[2]
    own = (Path(__file__).resolve().parent / 'module-order.txt').read_text().split()
    common = (top / 'upstream/module-order.txt').read_text().split()
    replacements = {'tlsc6x.ko': 'chipone_tddi.ko',
                    'aw32257_charger.ko': 'bq2560x-charger.ko'}
    requested = own + [replacements.get(name, name) for name in common]
    return runpy.run_path(str(top / 'devices/common/bringup-probe.py'))['module_order'](
        Path(kernel) / 'modules', requested, release)


def stage(root):
    root = Path(root).resolve()
    if os.name == 'nt' or root == Path('/'):
        raise ValueError('Use Linux/WSL with an offline CP3NV1 root')
    marker = root / 'etc/e5/device-profile'
    if marker.exists() and marker.read_text().strip() != 'cp3nv1':
        raise ValueError('Refusing to convert another device profile')
    for name in ('etc/init.d/e5-vendor', 'etc/init.d/e5-sipc-wwan',
                 'usr/libexec/e5-infoscreen/session', 'usr/share/rpcd/ucode/e5-infoscreen.uc'):
        if not (root / name).is_file():
            raise ValueError('Missing shared base component: ' + name)
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text('cp3nv1\n')
    for name, value in (('device-model', 'CP3NV1'), ('device-hostname', 'Coolpad-CP3NV1')):
        (marker.parent / name).write_text(value + '\n')

    shared = runpy.run_path(str(TOP / 'devices/e5/stage.py'))
    copy, link = shared['copy'], shared['link']
    for path in (TOP / 'rootfs/overlay/opt/e5').iterdir():
        if path.is_file():
            copy(root, path, 'opt/e5/' + path.name)

    runpy.run_path(str(TOP / 'devices/wifi-common.py'))['stage'](root)
    runpy.run_path(str(TOP / 'devices/modem-recovery.py'))['stage'](root)
    runpy.run_path(str(TOP / 'devices/battery-guard.py'))['stage'](root)

    for name in ('etc/init.d/e5-board-identity', 'etc/uci-defaults/97-e5-hostname'):
        copy(root, TOP / 'openwrt/overlay' / name, name)
    link(root, 'S11e5-board-identity', 'e5-board-identity')

    runpy.run_path(str(TOP / 'devices/t551m/ui.py'))['stage'](root, profile='cp3nv1')
    shared['stage_nv'](root)

    for source, target in (
        ('charge-mode.py', 'usr/libexec/e5-charge-mode'),
        ('charge-screen.py', 'usr/libexec/e5-charge-screen'),
        ('charge-art.zip', 'usr/share/e5-charge/art.zip'),
        ('charge-mode-service', 'etc/init.d/e5-charge-mode'),
        ('usb-service', 'etc/init.d/t551m-usb'),
        ('usb-host-storage.modules', 'etc/modules.d/usb-host-storage'),
        ('usb-host-network.modules', 'etc/modules.d/usb-host-network'),
    ):
        copy(root, TOP / 'devices/t551m' / source, target,
             0o644 if source.endswith(('.zip', '.modules')) else 0o755)
    link(root, 'S14e5-charge-mode', 'e5-charge-mode')
    link(root, 'S25t551m-usb', 't551m-usb')

    (root / 'usr/share/e5-infoscreen/ADAPTATION').write_text('cp3nv1-bringup-v1\n')
    # UFS storage; install the shared static e5-ufs-id READ-DESCRIPTOR helper.
    (root / 'etc/e5/storage-kind').write_text('ufs\n')
    runpy.run_path(str(TOP / 'devices/common/stage-ufs.py'))['stage'](root)
    (marker.parent / 'feature-port.json').write_text(json.dumps({
        'profile': 'cp3nv1', 'schema': 1, 'status': 'bringup',
        'hardware_validation': 'in progress; charger/touch/PA routes and audio firmware not yet verified on target',
        'vendor_abi': 'arm64', 'display': [1080, 2408],
        'audio_amplifier': 'AW87xxx (acf/params staged; machine-hook profile switch pending)',
        'staged_features': ['aurora', 'dashboard', 'dual-sim', 'traffic', 'sms',
                            'at-workers', 'pre-dial-replay', 'mobile-screen',
                            'phone-hfp', 'cpu-controls', 'usb-controls',
                            'charger-boot', 'isolated-nv'],
    }, indent=2) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    stage(parser.parse_args().root)
