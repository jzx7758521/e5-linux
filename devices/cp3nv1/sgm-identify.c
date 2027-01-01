/* CP3NV1 master charger identification: single I2C address 0x1a, SGM41513.
 * Read REG0B before any charger register write; do not probe from DT alone.
 * The alternate 0x6b dummy-device transport from the P720S11 donor does not
 * exist on this handset and is intentionally omitted.
 */
#include <linux/delay.h>

static int cp3nv1_read_id(struct bq2560x_charger_info *info, u8 *id)
{
	int ret, attempt;

	for (attempt = 0; attempt < 6; attempt++) {
		ret = bq2560x_read(info, BQ2560X_REG_B, id);
		if (ret != -ENXIO && ret != -EREMOTEIO && ret != -EIO)
			return ret;
		if (attempt < 5)
			usleep_range(5000, 5500);
	}
	return ret;
}

static int cp3nv1_identify(struct bq2560x_charger_info *info)
{
	const char *name;
	u8 id = 0;
	int ret;

	if (info->client->addr != 0x1a)
		return dev_err_probe(info->dev, -ENODEV,
				     "unsupported CP3NV1 charger address %#x\n",
				     info->client->addr);

	ret = cp3nv1_read_id(info, &id);
	name = ret < 0 ? "SGM41513" : cp3nv1_charger_name(id);

	strscpy(info->charge_ic_vendor_name, name,
		sizeof(info->charge_ic_vendor_name));
	dev_info(info->dev, "CP3NV1 charger %s at 0x1a, REG0B=%#x%s\n",
		 name, id, ret < 0 ? " (id read failed, fallback)" : "");
	return 0;
}
