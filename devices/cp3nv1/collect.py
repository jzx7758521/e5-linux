#!/usr/bin/env python3
"""Read-only stock evidence for CP3NV1 / agn2262SG (UMS9620); never reads raw NV.

Binary reads are accepted only after comparison with the source SHA256.
No property changes, block writes, partition mounts, reboots or USB changes.
Mirror of devices/changxing60/collect.py, adapted to the CP3NV1 UFS topology
(by-name sdaN nodes, 22000000.ufs controller).
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--adb', default='adb')
    parser.add_argument('--serial', required=True)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--references-only', action='store_true', help='Collect selected stock drivers, firmware and RIL; reuse initial capture')
    args = parser.parse_args()
    adb = [args.adb, '-s', args.serial, 'shell', 'su', '-c']

    def read(command, timeout=180):
        # This device's su uses a PTY; suppress its newline conversion. The
        # source hash below rejects a damaged binary rather than repairing it.
        return subprocess.check_output(adb + ['stty -onlcr 2>/dev/null; ' + command], timeout=timeout)

    def text(command):
        return read(command).decode('utf-8', 'replace').replace('\r\n', '\n').strip()

    def read_binary(command, timeout=300):
        # Old adb on this host has no exec-out and cannot pull sysfs/block
        # nodes, so binaries are carried as a single-line base64 stream.
        raw = subprocess.check_output(adb + ['stty -onlcr 2>/dev/null; ' + command], timeout=timeout)
        return base64.b64decode(''.join(raw.decode('ascii', 'ignore').split()))

    if (text('getprop ro.product.model'), text('getprop ro.product.device')) != ('CP3NV1', 'CP3NV1'):
        raise ValueError('Expected Coolpad CP3NV1 / agn2262SG (ro.product.device=CP3NV1)')
    if 'uid=0(root)' not in text('id'):
        raise ValueError('Root access required')
    slot = text('getprop ro.boot.slot_suffix')
    if slot not in ('_a', '_b'):
        raise ValueError('Unknown current Android slot')
    args.out.mkdir(parents=True, exist_ok=True)
    manifest_path = args.out / 'manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {
        'format': 1, 'profile': 'cp3nv1', 'model': 'CP3NV1', 'board': 'CP3NV1',
        'hardware': 'agn2262SG', 'android_slot': slot[1:], 'device_modified': False, 'files': {}}
    if manifest.get('android_slot') != slot[1:]:
        raise ValueError('Existing capture belongs to another running slot; keep it and select a different output')

    def record(name, data, source, checksum=None):
        checksum = checksum or hashlib.sha256(data).hexdigest()
        destination = args.out / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        manifest['files'][name] = {'bytes': len(data), 'sha256': checksum, 'source': source}
        manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        print(name, len(data), flush=True)

    def file(name, source, limit=None):
        quoted = shlex.quote(source)
        exists = text('test -r ' + quoted + ' && echo yes || true')
        if exists != 'yes':
            print('not available:', source, flush=True)
            return
        if limit is None:
            digest_cmd = 'sha256sum ' + quoted
            b64_cmd = 'base64 -w0 ' + quoted
        else:
            digest_cmd = f'dd if={quoted} bs=4096 count={limit} 2>/dev/null | sha256sum'
            b64_cmd = f'dd if={quoted} bs=4096 count={limit} 2>/dev/null | base64 -w0'
        checksum = text('(' + digest_cmd + ')').split()[0]
        old = manifest['files'].get(name)
        destination = args.out / name
        if old and old['sha256'] == checksum and destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == checksum:
            print('verified existing:', name, flush=True)
            return
        data = read_binary(b64_cmd)
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError('Binary transfer checksum mismatch: ' + source)
        record(name, data, source, checksum)

    if args.references_only:
        candidates = text('find /vendor/lib/modules /vendor_dlkm/lib/modules /vendor/firmware /odm/firmware -maxdepth 2 -type f 2>/dev/null; true').splitlines()
        names = {'ufs_sprd_qogirn6pro.ko', 'chipone-tddi-icnl9916.ko',
                 'sgm41513-charger.ko', 'eta6937-charger.ko', 'sprd-charger-manager.ko',
                 'sc27xx_fuel_gauge.ko', 'agn_ump9620_fast_charger.ko', 'bq2560x-charger.ko',
                 'snd-soc-sprd-codec-aw87xxx.ko', 'sprd-drm.ko',
                 'aw87xxx_acf.bin', 'chipone_firmware.bin', 'awinic_params.bin'}
        for source in candidates:
            basename = Path(source).name
            if basename in names:
                file('reference/' + source.lstrip('/'), source)
        for source in ('/vendor/lib64/libimpl-ril.so', '/vendor/bin/modem_control',
                       '/vendor/bin/cp_diskserver', '/vendor/bin/refnotify',
                       '/odm/etc/audio_route.xml', '/odm/etc/audio_route_ab.xml', '/odm/etc/audio_pga.xml',
                       '/odm/etc/audio_params/sprd/audio_pga.xml', '/odm/etc/audio_params/sprd/codec.xml'):
            file('reference/' + source.lstrip('/'), source)
        return

    commands = {
        'properties.txt': 'getprop', 'uname.txt': 'uname -a', 'cmdline.txt': 'cat /proc/cmdline',
        'bootconfig.txt': 'cat /proc/bootconfig 2>/dev/null; true',
        'mounts.txt': 'cat /proc/mounts; df -h /data', 'dmesg.txt': 'dmesg',
        'partitions.txt': 'ls -l /dev/block/by-name; cat /proc/partitions',
        'storage.txt': '''ls -l /sys/class/block/
grep -H . /sys/class/block/sd*/start /sys/class/block/sd*/size /sys/class/block/sd*/partition /sys/class/block/sd*/queue/logical_block_size /sys/class/block/sd*/queue/physical_block_size 2>/dev/null
cat /sys/bus/platform/devices/22000000.ufs/of_node/compatible 2>/dev/null
grep -H . /sys/bus/platform/devices/22000000.ufs/string_descriptors/* 2>/dev/null
echo --device_descriptor--; cat /sys/bus/platform/devices/22000000.ufs/device_descriptor 2>/dev/null
echo --geometry_descriptor--; cat /sys/bus/platform/devices/22000000.ufs/geometry_descriptor 2>/dev/null
echo --health_descriptor--; cat /sys/bus/platform/devices/22000000.ufs/health_descriptor 2>/dev/null''',
        'inputs.txt': 'cat /proc/bus/input/devices', 'modules.txt': 'cat /proc/modules',
        'i2c.txt': 'grep -H . /sys/bus/i2c/devices/*/name',
        'power.txt': 'grep -H . /sys/class/power_supply/*/uevent',
        'display.txt': 'wm size; wm density; grep -H . /sys/class/backlight/*/brightness /sys/class/backlight/*/max_brightness 2>/dev/null; dumpsys SurfaceFlinger --display-id',
        'crypto.txt': 'getprop ro.crypto.state; getprop ro.crypto.type; cat /vendor/etc/fstab* /odm/etc/fstab* 2>/dev/null; true',
        'sound.txt': 'cat /proc/asound/cards; cat /proc/asound/pcm; ls /odm/etc/audio* /vendor/etc/audio* 2>/dev/null; true',
        'cpu.txt': 'grep -H . /sys/devices/system/cpu/cpufreq/policy*/scaling_driver /sys/devices/system/cpu/cpufreq/policy*/scaling_available_frequencies /sys/devices/system/cpu/cpufreq/policy*/scaling_governor',
        'runtime-files.txt': 'find /vendor/lib/modules /vendor_dlkm/lib/modules /odm/firmware /vendor/firmware -maxdepth 2 -type f 2>/dev/null; ls /vendor/bin/*modem* /vendor/bin/*diskserver* /vendor/bin/refnotify /vendor/lib64/*ril* /vendor/lib/*ril* 2>/dev/null; true',
    }
    for name, command in commands.items():
        record(name, read(command).replace(b'\r\n', b'\n'), command)
    file('live.dtb', '/sys/firmware/fdt')
    file('config.gz', '/proc/config.gz')
    for partition in ('boot_a', 'boot_b', 'vendor_boot_a', 'vendor_boot_b', 'init_boot_a', 'init_boot_b',
                      'dtb_a', 'dtb_b', 'dtbo_a', 'dtbo_b', 'uboot_a', 'uboot_b', 'sml_a', 'sml_b',
                      'teecfg_a', 'teecfg_b', 'trustos_a', 'trustos_b', 'vbmeta_a', 'vbmeta_b',
                      'l_agdsp_a', 'l_agdsp_b'):
        file(partition + '.img', '/dev/block/by-name/' + partition)
    file('misc-head.bin', '/dev/block/by-name/misc', limit=1)


if __name__ == '__main__':
    main()
