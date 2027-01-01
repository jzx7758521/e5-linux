# 酷派大观3 / CP3NV1（agn2262SG）离线移植 · 探针首轮

本 profile 为 Unisoc UMS9620 探针首轮（bring-up probe），沿用上游 e5-linux 框架。
**首轮只追求内核 Image + 模块编译通过与串口/显示/USB 基础探测**；触摸、充电、功放、
音频等板级适配在对应上游驱动与板级补丁补齐后再回填。离线检查不等于实机验收。

## 实机探针结果（2026-12-31，adb Magisk root，/proc/device-tree + dmesg + 总线枚举）

| 项 | 实测值 | 依据 |
| --- | --- | --- |
| 型号 / 板名 | Coolpad CP3NV1（大观3），设计板名 `agn2262SG` | getprop ro.hardware / ro.product.board |
| SoC | Unisoc UMS9620（T760，qogirn6pro / sharkl6Pro），ARMv8 | compatible `sprd,ums9620`，PMIC 7520 |
| 原厂指纹 | `Coolpad/CP3NV1/CP3NV1:13/CP25P.240514.0S.DGY/1715655315:user/release-keys` | getprop |
| 原厂内核 | 5.4.210-android12-9-g5ba7e78de5c6 | uname |
| 面板 | `LCD_ICNL9922C_MIPI_SHARP`，1080×2408（hactive 1080 / vactive 2408），像素时钟 384 MHz，dtbo_idx=0 | cmdline `lcd_name/lcd_size`，DT display-timings，dmesg CTS |
| 触摸 | Chipone TDDI，**SPI1.0**（compatible `chipone-tddi`），分辨率 1079×2407，rows 36 / cols 18，flip_x=0 flip_y=0 swap_axes=0；固件 hwid 99c220 fwid 9965 ver 01a3，文件名 `chipone_firmware.bin`；原厂 KO `chipone-tddi-icnl9916.ko` | /sys/bus/spi/devices/spi1.0，dmesg CTS-* |
| 主充电 | **sgm41513-charger**，I2C-2 @ 0x1a（compatible `Sgm,sgm41513_chg`）；原厂 KO `sgm41513-charger.ko` | I²C 枚举，dmesg sgm41513_chg 2-001a |
| 副充电 | **eta6937-charger**，I2C-3 @ 0x6a（compatible `eta,eta6937_chg`）；charger-manager 列表 `sgm41513_charger eta6937_charger`；原厂 KO `eta6937-charger.ko` | I²C 枚举，DT charger-manager |
| 电量计 | sc27xx FGU（`cm-fuel-gauge: sc27xx-fgu`）；原厂 KO `sc27xx_fuel_gauge.ko`；快充 psy `agn_ump9620_fast_charger.ko` | DT charger-manager，原厂 modules.load |
| 电池 | 设计 4384 mAh；上限电压 4.45 V；最低 3.50 V；截止电流 180 mA；满充电流 210 mA；快充阈值 4.10 V；内阻 20 mΩ | DT battery（BE u32 解码） |
| 功放 | **aw87xxx**，I2C-6 @ 0x58（compatible `awinic,aw87xxx_pa`）；原厂 KO `snd-soc-sprd-codec-aw87xxx.ko`；固件 `/vendor/firmware/aw87xxx_acf.bin`、`awinic_params.bin`；另有 ucp1301 KO 已加载但 DT 未绑定 | I²C 枚举，DT sound |
| 音频编解码 | VBC v4 codec（compatible `unisoc,vbc-v4-codec-sc2730`），hw whale；原厂 KO `snd-soc-sprd-vbc-v4.ko` 等 | DT sound，getprop ro.hardware.audio.primary |
| WCN | **marlin3_lite**，组合芯片 SC2355（SDIO）；驱动 `wcn_bsp.ko`、`sprd_wlan_combo.ko`、`sprdbt_tty.ko`；固件 `/odm/firmware/wcnmodem.bin`、`gnssmodem.bin`、`wifi_board_config.ini`、`bt_configure_pskey.ini`、`fm_board_config.ini` | getprop ro.vendor.wcn.*，dmesg sc2355_sdio |
| 蜂窝 | 5G_MODEM_V2_23A_W23.50.1（ums9620_modem），双卡 dsds，NR_TL_LF_W_G | getprop gsm.version.baseband |
| 其他 | DP redriver `ptn38003a` I2C-6 @ 0x30；指纹 microarray SPI0.0 / silead spidev SPI0.2（首轮不涉及） | I²C/SPI 枚举 |
| 存储 | UFS（`boot_devices=soc/.../22000000.ufs`，`sprdboot.flash=ufs`），6 GB RAM / 128 GB | cmdline |
| 启动链 | boot 64 MiB、vendor_boot 100 MiB v4；基础 FDT @ vendor_boot 偏移 27447360；DTBO 15 项；dtb_a.img 全零 | 备份解析 |
| 串口 cmdline | `earlycon=sprd_serial,0x20210000,115200n8 console=ttyS1,115200n8` | cmdline |

备份位置（本机，不随固件发布）：
`E:\kupaidaguan3\1\a`（A/B 全分区）、`D:\备份(2405)`（同机另一套 .bin）。

## 首轮未落地、留待后续轮次的项

- 触摸：复用 41s 社区 chipone_tddi_mmi 包为 `cp3nv1-chipone/`，`touch.py` 拷包 + 登记 `CONFIG_TOUCHSCREEN_CP3NV1_CHIPONE=n`；已剥离 41s panel 双固件选择（去 `yuanhang41s-panel.h`、bootargs switch、双固件 MODULE_FIRMWARE，固件名缺省 `chipone_firmware.bin`），并借 41s `spi.py` 挂 SPRD SPI 控制器全双工/RX 完成/中断清零补丁。待办：ICNL9916 HWID/FWID 表条目（需实机 hwid/fwid 对照与 flash 布局）、固件 OTA/ESD/earjack/charger-detect 板级核对。
- 充电：eta6937 副充骨架已从 y60 移植（`charger.py` + `eta6937-charger.c` + `cp3nv1-charge-profile.h`，CONFIG 仍 `n`），电压上限已放宽到 4450 mV（set_voltage 钳位 3500~min(battery_max,4450)，20mV/步，hw_init 校验上界 4450）；DCP/JEITA 钩子 `cp3nv1_dcp_profile` matcher 返回 false，不改原厂电流。sgm41513 主充走**路线 B**（复用 baseline bq2560x 框架做 SGM 变体）：变体源备货（`sgm-charge-current.h` 分段 ICHG/ITERM、`sgm-variants.h` 分派、`sgm-identify.c` 单地址 0x1a REG0B 识别）、基线 API 对齐（probe 签名/of_node→fwnode/remove void/GPIOF_IN/include）、identify 分派接线、终端电压改用电池 profile `voltage_max_microvolt`（4450mV）均已落地并过闸。待办：ICHG/ITERM 分段编码替换、实机读出 REG0B PN 与电流表后校准编码表；快充 psy `ump9260_fast_charger` 待适配。
- 功放：codec 控件注册钩子已接进 UMP9620 codec probe（`audio.py`）；待办：对照 baseline `sprd-asoc-card-utils-hook.c` 解析 `spk-ext-pa-info=<0 0 0 4>` 字段后再接 machine-hook `set_profile(0, Music/Off)`（保留 Receiver），固件参数进 rootfs、DAPM/monitor/vmax/ESD 实机核对。
- GPU：已核对——同 SoC 参考成品（yuanhang41s/changxing60）OpenWrt 路线用 `CONFIG_DRM_PANFROST=m` + `CONFIG_UNISOC_IOMMU=m`，模块清单为 `gpu-sched.ko` / `panfrost.ko` / `unisoc-iommu.ko`，**不含原厂 mali_kbase**；本 profile 沿用 panfrost，module-order 与成品一致。
- WCN 固件、MAC/BT 地址来源；蜂窝 NV / modem_control 采集。

## 结构与复用

- `build-kernel.py`：薄封装，交给 `devices/yuanhang41s/build-kernel.py`，profile=`cp3nv1`。
- `prepare-kernel.py`：在 m8 UMS9620 基线之上叠加公共 UFS / 显示 / USB 修复；经 m8 入口的 `charger_adapter` 挂上 cp3nv1 充电适配器（eta6937 骨架），不引入供体触摸、功放适配。
- `charger.py`：拷入 eta6937 驱动 / power-probe.h / 板级电池 profile，登记 Kconfig/Makefile；并把 SGM41513 主充变体源（identify / 分段编码表）暂存到 power/supply 目录、登记 bq2560x 符号，正文暂不接。探针轮不改动 `sprd_battery_info.c`，DCP 策略仍由原厂 DT 持有。
- `kernel.config`：首轮探针 delta；充电/触摸/功放驱动先置 `n`，待板级补丁落地再开。
- `module-order.txt`：公共 modem/显示/WCN/振动/按键模块顺序（对照原厂 modules.load 裁剪）。

## 复现入口（Linux 构建机 / fork Actions）

```sh
python3 tools/build-profile-kernel.py --workspace <ws> --profile cp3nv1 --jobs 8
# 或 CI 直达：
python3 devices/cp3nv1/build-kernel.py --kernel <src> --build <objects> \
  --base-config <m8/config> --out <kernels/cp3nv1> --jobs 8
```

## 边界

- 不继承任何供体（41S / changxing60 / y60）的电池表、触摸固件、BSP 镜像或音频音量策略。
- 未实测前不声称显示、触摸、充电、音频、蓝牙、蜂窝或联网可用。
