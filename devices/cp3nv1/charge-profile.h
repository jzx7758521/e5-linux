/* SPDX-License-Identifier: GPL-2.0-only */
/* CP3NV1 (agn2262SG, UMS9620) battery fingerprint from the on-device stock FDT.
 *
 * Stock DCP/JEITA policy is retained for the probe round: this profile only
 * identifies the installed battery so the later ETA6937/SGM41513 charger
 * adapters can be tuned against a known-good profile.
 *
 * The JEITA temp/recovery_temp fields are the kernel-decoded values
 * (DT u32 minus 1000, in 0.1 C), matching sprd_battery_init_jeita_table.
 *
 * TODO: once the charger adapters probe, decide whether the DCP current or
 * any JEITA region needs an OpenWrt-side override; currently the function
 * never rewrites the stock currents/voltages. The cold JEITA row was checked
 * against the on-device battery2 node and the kernel -1000 decode in
 * sprd_battery_init_jeita_table: DT 1000 decodes to temp 0 (no negative offset).
 */
static bool cp3nv1_dcp_profile(struct sprd_battery_info *info)
{
	static const struct sprd_battery_jeita_table original[] = {
		{ 0, 30, 0, 4450000 },
		{ 150, 180, 880000, 4450000 },
		{ 450, 420, 2000000, 4450000 },
		{ 550, 520, 2000000, 4100000 },
	};
	struct sprd_battery_jeita_table *t = info->jeita_table[SPRD_BATTERY_JEITA_DCP];
	unsigned int i;

	if (info->charge_full_design_uah != 4384000 ||
	    info->constant_charge_voltage_max_uv != 4450000 ||
	    info->voltage_min_design_uv != 3500000 ||
	    info->cur.dcp_cur != 2000000 || info->cur.dcp_limit != 2000000 ||
	    !t || info->sprd_battery_jeita_size[SPRD_BATTERY_JEITA_DCP] != ARRAY_SIZE(original))
		return false;
	for (i = 0; i < ARRAY_SIZE(original); i++)
		if (t[i].temp != original[i].temp || t[i].recovery_temp != original[i].recovery_temp ||
		    t[i].current_ua != original[i].current_ua || t[i].term_volt != original[i].term_volt)
			return false;

	/* Keep the factory 2.0 A DCP and stock JEITA regions; no override yet. */
	return false;
}
