/* SPDX-License-Identifier: GPL-2.0-only */
/* CP3NV1 SGM41513 (I2C 0x1a) ICHG segmented encoding.
 *
 * The segment base/step table is the verified SGM41513 map from the
 * yuanhang41s stock sqc_bq2560x.ko (REG02): eight groups, 6-bit code.
 * Ceiling 3000 mA matches the donor SGM41513 setter; the CP3NV1 master
 * charger's actual ICHG ceiling is still to be confirmed on-device.
 * This header is staged for the route-B bq2560x variant port; the driver
 * itself stays off (CONFIG_CHARGER_BQ2560X_SPRD=n) in the probe round.
 */
#ifndef CP3NV1_SGM_CHARGE_CURRENT_H
#define CP3NV1_SGM_CHARGE_CURRENT_H

static const unsigned int cp3nv1_ichg_base[] = {0, 40, 130, 300, 540, 1020, 1500, 2460};
static const unsigned int cp3nv1_ichg_step[] = {5, 10, 20, 30, 60, 60, 120, 120};

static inline unsigned int cp3nv1_charge_ma(unsigned int code)
{
	unsigned int group = (code & 63) >> 3;
	unsigned int ma = cp3nv1_ichg_base[group] + (code & 7) * cp3nv1_ichg_step[group];

	return ma > 3000 ? 3000 : ma;
}

static inline unsigned int cp3nv1_charge_code(unsigned int ma)
{
	static const unsigned int high[] = {35, 120, 270, 510, 960, 1440, 2340, 3000};
	unsigned int group, n;

	if (ma > 3000)
		return 63;
	for (group = 0; group < 7 && ma > high[group]; group++) {}
	n = ma >= cp3nv1_ichg_base[group] ?
		(ma - cp3nv1_ichg_base[group]) / cp3nv1_ichg_step[group] : 0;
	if (n > 7)
		n = 7;
	return group && !n ? (group << 3) - 1 : (group << 3) | n;
}

#endif
