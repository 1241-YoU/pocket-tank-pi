# Pocket Tank Lite — Pi 4 + 1.54" Pepper's Ghost Cube

> 微机原理与微系统 期末项目  
> 树莓派 4B + 1.54" 240×240 ST7789 + 25.4mm 分光棱镜  
> 像素鱼缸 · 轻量行为系统 · 手机网页控制

![Pixel fish](docs/media/pixel_fish.png)

## 项目是什么

一个桌面级“悬浮鱼缸”：

- 1.54" 240×240 IPS 屏朝上放置；
- 25.4mm 50:50 分光棱镜放在屏幕上方；
- 屏幕显示黑底像素鱼缸，鱼像浮在透明立方体里；
- 树莓派 4B 负责渲染、行为逻辑和手机网页服务；
- 手机浏览器打开 Pi 的网页，可以喂食、开关灯、查看鱼的状态；
- 鱼有饥饿、能量、好奇、无聊、压力、信任等驱动，会自己选择找食、休息、探索、跟随、玩耍。

这是 **Pocket Tank 风格的轻量行为版**，不是原版 Pocket Tank 的 14M 参数 LLM，也不是它的完整商店/图鉴/繁殖系统。原版参考见 [NOTICE.md](NOTICE.md)。

## 当前状态（截至 2026-12-23 交接）

### 已完成

- 1.54" ST7789 240×240 SPI 屏点亮，红/绿/蓝/白和文字测试通过；
- 240×240 像素鱼缸：7 条鱼、气泡、水草、自动喂食；
- 7 个像素鱼种：蓝鳍金枪鱼、黄鳍金枪鱼、欧洲沙丁鱼、大西洋鲑、溪红点鳟、河鲈、白斑狗鱼；
- 轻量行为系统：6 个驱动、5 个目标，效用函数选择目标；
- 手机网页控制：`/api/state`、`/api/feed`、`/api/light`；
- 网页测试：喂食后食物数量增加、灯光可切换、7 条鱼状态可读；
- 显示刷新约 22–29 fps。

### 尚未完成 / 交接注意

- Pi 在交接前已离线/SSH 超时，网页服务需要重新启动；
- 无 systemd 开机自启，当前需要手动运行；
- ASRPRO-4M 还没有配置命令词和串口输出；
- 7" HDMI 控制台尚未接入（`xrandr` 里 HDMI 是 disconnected）；
- 没有摄像头/手势识别；
- 没有实现 Pocket Tank 的 14M LLM、商店、图鉴、繁殖；
- 1.54" 240×240 对完整 Pocket Tank UI 来说太小，只适合“鱼缸主画面 + 手机控制”。

详细进度、已知问题和下一步见 [docs/PROGRESS.md](docs/PROGRESS.md)。

## 硬件

| 器件 | 说明 |
|---|---|
| Raspberry Pi 4B | 2GB，Raspbian 13 (Trixie)，Python 3.13.5 |
| 1.54" 240×240 IPS 屏 | ST7789，8 pin SPI 模块，3.3V 逻辑，无触摸 |
| 25.4mm 分光棱镜 | 50:50，光学级；1.54" 有效区约 27.6mm，会裁边约 1.1mm/边 |
| 7" HDMI 屏 | 可选控制台；5V 2A 独立供电；当前未接入 |
| ASRPRO-4M | USB-C CH340 / UART；当前未配置命令与串口输出 |
| 其他套件 | PCF8591、PS2 摇杆、超声波、LED/按键/蜂鸣器，尚未接入 |
| 电源 | Pi 5V 3A；7" 屏 5V 2A；ASRPRO 5V >500mA；不要从 Pi 的 5V 排针硬带 7" 屏 |

接线见 [docs/WIRING.md](docs/WIRING.md)。

## 软件

### 环境

```bash
sudo apt update
sudo apt install -y python3-pygame python3-numpy python3-spidev \
  python3-gpiozero python3-pil python3-serial python3-smbus2
```

系统里已实测可用的版本：

- Python 3.13.5
- pygame 2.6.1
- numpy 2.2.4
- spidev 3.6
- gpiozero 2.0.1
- Pillow 11.1.0
- pyserial 3.5

### 启用 SPI

```bash
sudo raspi-config
# Interface Options -> SPI -> Enable
# 或直接确认 /boot/firmware/config.txt 里有 dtparam=spi=on
```

然后重启，确认：

```bash
ls /dev/spidev0.0
```

如果 RST 使用 GPIO24，需要确认没有 `dtoverlay=gpio-ir` / `gpio-ir-tx` 占用 GPIO24。当前项目的配置里已经注释掉了这两个 IR overlay。

### 运行

```bash
# 1) 屏幕测试：红/绿/蓝/白 + HELLO
python3 st7789_test.py

# 2) 简单鱼缸动画
python3 fish_tank.py

# 3) 轻量行为版（无网页）
python3 pocket_tank_lite.py

# 4) 行为版 + 手机网页（推荐）
FISH_DURATION=3600 python3 pocket_tank_web.py
```

`pocket_tank_web.py` 默认监听 `0.0.0.0:8080`。手机和 Pi 在同一 WiFi 时打开：

```text
http://<pi-ip>:8080
```

也可以把 `FISH_DURATION` 设小一点，例如 600 秒，方便测试。

### 手机网页 API

| 方法 | 路径 | 作用 |
|---|---|---|
| GET | `/` | 手机控制页面 |
| GET | `/api/state` | 当前灯光、食物数量、FPS、每条鱼的状态 |
| POST | `/api/feed` | 撒食（一次 4 颗） |
| POST | `/api/light` | 切换灯光 ON/OFF |

示例：

```bash
curl http://127.0.0.1:8080/api/state
curl -X POST http://127.0.0.1:8080/api/feed
curl -X POST http://127.0.0.1:8080/api/light
```

### 屏幕驱动

[st7789.py](st7789.py)：

- SPI0，40MHz，模式 0，RGB565；
- CS 使用 **GPIO27 软件片选**（`spi.no_cs = True`），没有使用硬件 CE0；
- DC = GPIO25，RST = GPIO24；
- `fill()` / `show()` 在发送像素数据前必须 `dc.on()`，否则会被屏幕当成命令，表现为黑屏/停在上一帧；
- 240×240，当前无旋转/镜像配置；如果鱼方向反了，改 `FLIP_X`/`FLIP_Y`。

## 行为系统（轻量版）

没有使用 Pocket Tank 的 14M LLM。每条鱼有：

- 驱动：`hunger`、`energy`、`curiosity`、`boredom`、`stress`、`trust`；
- 性格：`bold`、`social`、`lazy`；
- 目标：`seek_food`、`rest`、`explore`、`follow`、`play`；
- 效用函数定期打分，选最高分目标；目标有持续时间/重新选取；
- 食物存在时 `seek_food` 加分；饥饿高、能量低、压力高会改变权重；
- 吃掉食物后降低饥饿、提高信任、降低无聊；
- 休息时能量恢复，玩耍时能量消耗、无聊下降；
- 行为可解释，适合课程 PPT 画状态机/效用函数。

## 仓库结构

```text
pocket-tank-pi/
├── README.md
├── LICENSE
├── NOTICE.md
├── requirements.txt
├── .gitignore
├── st7789.py                 # ST7789 SPI 驱动
├── st7789_test.py            # 屏幕颜色/文字测试
├── fish_tank.py              # 简单鱼缸动画
├── fish_sprites.py           # 8 个像素鱼种
├── pocket_tank_lite.py       # 轻量行为系统
├── pocket_tank_web.py        # 行为 + 手机网页控制
├── docs/
│   ├── PROGRESS.md           # 已完成/未完成/交接计划
│   ├── WIRING.md             # 接线与接口
│   ├── PRESENTATION.md       # PPT/答辩提纲
│   └── media/
│       ├── fish_frame.png
│       └── pixel_fish.png
├── scripts/
│   ├── run_web.sh
│   ├── run_lite.sh
│   └── run_test.sh
└── deploy/
    └── pocket-tank-web.service
```

## 参考项目

- [OpenGhost](https://github.com/xanderchinxyz/OpenGhost) — Pepper's Ghost 光学/显示参考（MIT）
- [PocketReef](https://github.com/gmchenn-sys/pocket-reef) — 1.54" ST7789 鱼缸/接线参考（MIT）
- [Pocket Tank](https://github.com/mediacutlet/pocket-tank) — 行为设计灵感（PolyForm Noncommercial；未复制代码/模型/UI）
- [HoloCubic](https://github.com/peng-zhihui/HoloCubic) — 透明小电视/小立方体硬件形态参考（许可见原仓库）

## 许可与致谢

本项目自己的代码按 MIT 许可发布，见 [LICENSE](LICENSE)。  
Pocket Tank、OpenGhost、PocketReef、HoloCubic 等只作为设计/光学/接线参考，没有复制其源码或模型；具体见 [NOTICE.md](NOTICE.md)。如果要把本项目用于商业用途，请先确认第三方项目的许可要求。

## 课程交付

- 项目 PPT：见 [docs/PRESENTATION.md](docs/PRESENTATION.md) 提纲；
- 源码：本仓库；
- 汇报视频：出镜讲解，按 PPT 提纲；
- 演示视频：1.54" 立方体 + 手机喂食/灯光 + 鱼的行为；
- 组队登记：按课程通知里的在线文档登记。

## 快速交接

1. 先解决供电：Pi 用 5V 3A，7" 屏单独 5V 2A，ASRPRO 用带电源 USB Hub 或独立 5V；
2. `git clone` 本仓库到 Pi，或把文件拷到 `/home/hyw/ghostlab`；
3. 确认 `dtparam=spi=on`，运行 `python3 st7789_test.py`；
4. 运行 `FISH_DURATION=3600 python3 pocket_tank_web.py`，手机访问 `http://<pi-ip>:8080`；
5. 配置 ASRPRO（天问Block，UART0/9600 或 UART1 PA2/PA3），再接 Pi；
6. 接 7" HDMI 做控制台；
7. 做 PPT、汇报视频、演示视频。

更详细的下一步见 [docs/PROGRESS.md](docs/PROGRESS.md)。
