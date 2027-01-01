"""Register the stock AW87xxx profile controls on the CP3NV1 UMP9620 codec card.

The captured HAL routes the aw87xxx Receiver/Music profile through an ALSA
control. The in-tree aw87xxx driver implements that control registration but
its exported ``aw87xxx_add_codec_controls`` was never called from the codec
probe, so the sysfs profile existed while the ALSA card had no matching
control. This mirrors the changxing60 fix on the same UMP9620 baseline.

The aw87xxx driver itself stays on the baseline default (module); only the
codec probe registration is wired here. The speaker machine-hook profile
switch (Music/Off, preserve Receiver) is a separate, DT-dependent step and is
not landed yet.
"""
from pathlib import Path


def apply(kernel):
    path = Path(kernel) / 'sound/soc/sprd/unisoc/codec/ump9620/codec/sprd-codec.c'
    text = path.read_text()
    marker = '/* CP3NV1: register the stock AW87xxx Receiver/Music controls. */'
    if marker in text:
        return
    anchor = 'static int sprd_codec_soc_probe(struct snd_soc_component *codec)'
    if text.count(anchor) != 1:
        raise ValueError('Unexpected UMP9620 codec probe')
    text = text.replace(anchor, 'extern int aw87xxx_add_codec_controls(void *codec);\n\n' + anchor, 1)
    start = text.index(anchor)
    end = text.index('\n/* power down chip */', start)
    probe = text[start:end]
    if probe.count('\n\treturn 0;') != 1:
        raise ValueError('Unexpected codec probe completion')
    probe = probe.replace('\n\treturn 0;', '\n\t' + marker + '\n'
        '\tret = aw87xxx_add_codec_controls(codec);\n'
        '\tif (ret < 0)\n\t\treturn ret;\n\n\treturn 0;', 1)
    path.write_text(text[:start] + probe + text[end:])
