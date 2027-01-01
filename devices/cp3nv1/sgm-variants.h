/* SPDX-License-Identifier: GPL-2.0-only */
/* CP3NV1 SGM41513 (I2C 0x1a) variant dispatch.
 *
 * Unlike the P720S11 donor there is no alternate 0x6b address; this handset
 * owns a single 0x1a master charger. The REG0B PN bits follow the same
 * SGM41513 family layout as the verified 41S stock table, but the exact
 * CP3NV1 PN is still to be read on-device. Unknown PNs fall back to
 * "SGM41513" rather than failing probe; this is a probe-round staging.
 */
static const char *cp3nv1_charger_name(unsigned int id)
{
	switch ((id >> 3) & 15) {
	case 0: return "SGM41513";
	case 1: return "SGM41513A";
	case 2: return id & 4 ? "SGM41511" : "BQ25601";
	case 9: return "SY6974";
	default: return "SGM41513";
	}
}

static unsigned int cp3nv1_variant_charge_code(unsigned int ma)
{
	return cp3nv1_charge_code(ma);
}

static unsigned int cp3nv1_variant_charge_ma(unsigned int code)
{
	return cp3nv1_charge_ma(code);
}

static unsigned int cp3nv1_linear_term_code(unsigned int ma)
{
	return ma <= 60 ? 0 : ma > 959 ? 15 : (ma - 60) / 60;
}
