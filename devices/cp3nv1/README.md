# 酷派大观3 / CP3NV1（agn2262SG）离线移植 · 探针首轮

本 profile 为 Unisoc UMS9620 探针首轮（bring-up probe），沿用上游 e5-linux 框架。
**首轮只追求内核 Image + 模块编译通过与串口/显示/USB 基础探测**；触摸、充电、功放、
音频等板级适配在实机探针确认型号后再补。离线检查不等于实机验收。

## 原厂依据（来自本机分区备份）

| 项 | 值 |
| --- | --- |
| Android 型号 / 设备名 | `CP3NV1`（Coolpad 大观3），设计板名 `agn2262SG` |
| 平台 | Unisoc UMS9620（T760，qogirn6pro / sharkl6Pro），ARMv8 |
| 原厂指纹 | `Coolpad/CP3NV1/CP3NV1:13/CP25P.240514.0S.DGY/1715655315:user/release-keys` |
| 原厂内核 | 5.4.210-android12-9-g5ba7e78de5c6 |
| 存储 | UFS（FDT `ufs@2000000`、`ufs-sprd-qogirn6pro`、LDO_VDDUFS1V2） |
| 音频 | VBC v4 codec sc2730/sc27xx；AW87xxx 智能功放（I2C PA，型号待探针） |
| WCN | Marlin3 / marlin3_2，cpwcn_btwf |
| PMIC | ump9620_pmic（sc27xx），fast-chg / FGU / TCPC / PD / BC1P2 |
| 启动链 | boot 64 MiB、vendor_boot 100 MiB v4；基础 FDT 在 vendor_boot 偏移 27447360；DTBO 15 项 |
| cmdline | `console=ttyS1,115200n8` |

备份位置（本机，不随固件发布）：
`E:\kupaidaguan3\1\a`（A/B 全分区）、`D:\备份(2405)`（同机另一套）、`D:\daguan3\1`（super 解出分区）。

## 首轮未确定、待实机探针的项

- 面板型号 / 物理分辨率 / 像素时钟 / DSI lane 数；DTBO 实际选中项。
- 触摸 IC：候选 Chipone ICNL9916F、Focaltech FT8006S、Novatek NT36532、TD4320、TLSC6x；总线（I2C/SPI）、报文长度、固件版本。
- 充电器型号 / I2C 地址 / 芯片 ID；电池容量、上限电压、JEITA 表。
- 备用功放 / 编放型号；WCN 固件与 MAC 来源。

探针采集方式（参照上游 changxing60/y60 流程）：实机启动后读 `/proc/device-tree`、`dmesg`、
I²C/SPI 枚举、原厂模块符号表与 DT 属性，回填本目录的板级脚本与 `kernel.config`。

## 结构与复用

- `build-kernel.py`：薄封装，交给 `devices/yuanhang41s/build-kernel.py`，profile=`cp3nv1`。
- `prepare-kernel.py`：在 m8 UMS9620 基线之上叠加公共 UFS / 显示 / USB 修复；不引入供体触摸、充电、功放适配。
- `kernel.config`：首轮探针 delta；未知充电/触摸/功放驱动先置 `n`。
- `module-order.txt`：公共 modem/显示/WCN/振动/按键模块顺序。

## 复现入口（Linux 构建机，参照上游）

```sh
python3 tools/build-profile-kernel.py --workspace <ws> --profile cp3nv1 --jobs 8
# 或 CI 直达：
python3 devices/cp3nv1/build-kernel.py --kernel <src> --build <objects> \
  --base-config <m8/config> --out <kernels/cp3nv1> --jobs 8
```

## 边界

- 不继承任何供体（41S / changxing60 / y60）的电池表、触摸固件、BSP 镜像或音频音量策略。
- 未实测前不声称显示、触摸、充电、音频、蓝牙、蜂窝或联网可用。
