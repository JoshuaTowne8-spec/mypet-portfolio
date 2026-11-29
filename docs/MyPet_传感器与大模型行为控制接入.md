# MyPet 传感器与大模型行为控制接入

## 本轮交付

这一版把现有 Unity 数字宠物扩展成了可替换输入源的完整链路：

```text
ESP32-S3 / 摄像头
        ├─→ 传感器事实（UDP 27844）
        └─→ INMP441 PCM16（UDP 27845）
本地 Python 网关
        ├─→ Unity 传感器入口（UDP 27842，实时视线与状态）
        ├─→ Qwen Audio ASR Streaming（语音 → 最终文字）
        └─→ Qwen3.7-Flash（最终文字＋状态 → 行为计划）
                    ↓ 严格 JSON + 动作白名单
              Unity 行为入口（UDP 27843）
                    ↓ 二次校验
              现有动作、位移、转身与视线控制
```

![传感器与大模型架构](hardware/MyPet_传感器LLM架构图.svg)

核心原则是：大模型只决定“做什么”，Unity 决定“如何安全地做”。大模型不能控制骨骼、Animator 状态名、Transform、文件或代码。

## 硬件清单与接线

当前原型使用：

- ESP32-S3：采集低带宽传感器并经 Wi-Fi 发给电脑。
- MPR121：12 路电容触摸；第一版可以把所有电极合并为“有触摸/无触摸”。
- VL53L5CX：多区 ToF 距离，判断主人接近、停留、离开。
- INMP441：I2S 数字麦克风；ESP32 先计算音量特征，名字识别留在主机端。
- Logitech Brio 90：USB 连接电脑，检测人脸在视窗中的位置。

![ESP32-S3 接线](hardware/MyPet_ESP32S3_接线图.svg)

### 示例引脚表

> 这是通用 ESP32-S3 DevKit 的示例映射。烧录前必须核对实际开发板的引脚图，避开该板已经用于 Flash、PSRAM、USB 或启动配置的 GPIO。

| 功能 | 设备引脚 | ESP32-S3 示例 | 说明 |
| --- | --- | --- | --- |
| 电源 | MPR121 VIN/3V3 | 3V3 | 只使用 3.3V 逻辑 |
| 电源 | MPR121 GND | GND | 所有设备共地 |
| I²C | MPR121 SDA | GPIO8 | 与 ToF 共用总线 |
| I²C | MPR121 SCL | GPIO9 | 建议 400 kHz 以内 |
| 中断 | MPR121 IRQ | GPIO7 | 可选；当前固件也可轮询 |
| 地址 | MPR121 ADDR | GND | 默认地址 0x5A |
| 电极 | MPR121 ELE0…11 | 触摸铜箔 | 第一版可在软件中合并 |
| 电源 | VL53L5CX VIN/3V3 | 依转接板标注 | 裸芯片与 breakout 电压规则不同 |
| 电源 | VL53L5CX GND | GND | 共地 |
| I²C | VL53L5CX SDA/SCL | GPIO8/GPIO9 | 7 位地址 0x29（8 位写地址 0x52），与 0x5A 不冲突 |
| 中断 | VL53L5CX INT | GPIO10 | 可选；当前固件可轮询 |
| 使能 | VL53L5CX LPn | GPIO11 | 高电平工作；方便复位/多传感器改址 |
| 电源 | INMP441 VDD/GND | 3V3/GND | 不接 5V |
| I²S | INMP441 SCK | GPIO4 | BCLK |
| I²S | INMP441 WS | GPIO5 | 左右声道时钟 |
| I²S | INMP441 SD | GPIO6 | 麦克风数据输入 |
| 声道 | INMP441 L/R | GND | 固件配置为左声道；接 3V3 时要改为右声道 |
| 摄像头 | Brio 90 USB | Windows USB | 不连接 ESP32 |
| 主控 | ESP32 USB | Windows USB/5V 电源 | 供电、烧录、串口调试 |

### 电气注意事项

1. I²C 的 SDA/SCL 是开漏信号，需要上拉。多数 MPR121 和 VL53L5CX breakout 已带上拉；如果两块板都带强上拉，需检查并联后的等效阻值。
2. VL53L5CX 官方芯片支持的供电组合与具体 breakout 的 `VIN` 设计不是同一件事。必须按购买板卡说明接电，不能只凭模块名称判断。
3. MPR121 工作电压为 1.71–3.6 V；NXP 已把该器件标为不再制造，原型可继续使用，但量产前应评估供应替代。
4. ESP32-S3 的 GPIO Matrix 允许灵活映射 I²C/I²S，但各开发板对部分 GPIO 有自己的占用。示例 GPIO 只在确认板卡后使用。

参考：

- [ST VL53L5CX 数据手册](https://www.st.com/resource/en/datasheet/vl53l5cx.pdf)
- [ST VL53L5CX ULD 使用指南](https://www.st.com/resource/en/user_manual/dm00797144-a-guide-to-using-the-vl53l5cx-multizone-timeofflight-ranging-sensor-with-wide-field-of-view-ultra-lite-driver-uld-stmicroelectronics.pdf)
- [NXP MPR121 数据手册](https://www.nxp.com/docs/en/data-sheet/MPR121.pdf)
- [Espressif ESP32-S3 GPIO](https://docs.espressif.com/projects/esp-idf/en/release-v5.5/esp32s3/api-reference/peripherals/gpio.html)
- [Espressif ESP32-S3 I²C](https://docs.espressif.com/projects/esp-idf/en/v5.3.4/esp32s3/api-reference/peripherals/i2c.html)
- [Espressif ESP32-S3 I²S](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/i2s.html)

## 软件组件

### Unity

- `Assets/MyPetDemo/PetSensorHub.cs`
  - 接收 ToF、麦克风、触摸、人脸位置等事实。
  - UDP 端口：`27842`。
- `Assets/MyPetDemo/PetLLMActionBridge.cs`
  - 只监听本机 `127.0.0.1:27843`。
  - 校验消息类型、动作名、重复请求、冷却时间和最大包长。
  - 接受计划后调用现有 `PetExperienceDemo.Dispatch(...)`，因此继续使用现有位移、转身、注意力和动作编排。
- `Assets/MyPetDemo/PetExperienceDemo.cs`
  - 现有交互与动作编排的唯一语义入口。
- `Assets/MyPetDemo/PetAttentionController.cs`
  - 人脸位置只在允许追踪的原地动作中控制头部；走、跑、特殊动作仍锁定视线。

### 本地网关

- `tools/mypet_llm_gateway.py`
  - 接收 ESP32/摄像头数据。
  - 进行去抖、事件检测、数据汇总。
  - 默认行为模型为 `qwen3.7-flash`；无 API 或网络失败时自动使用离线规则。
  - 使用 `--enable-asr` 后，在 UDP `27845` 接收 INMP441 的 16 kHz/单声道/PCM16 音频，并连接 `qwen-audio-3.1-asr-flash-streaming`。
  - ASR 中间结果只用于日志；仅最终句触发一次行为决策，避免同一句话形成动作队列。
  - API 密钥只读取 `DASHSCOPE_API_KEY`（或通用的 `MYPET_LLM_API_KEY`）环境变量，不写入 Unity、固件、配置或日志。
  - 仍可通过 `MYPET_LLM_PROVIDER=openai` 切回 OpenAI，不影响 Unity 与硬件协议。
- `config/pet_personality.json`
  - 保存性格连续参数、行为风格和后续可扩展的系统提示词。
- `tools/mypet_camera_bridge.py`
  - Brio 90 的本地头部与手部位置入口。
  - 使用 OpenCV 检测主人头部、MediaPipe 检测手部。手部框面积达到阈值时，Unity 优先让小猫看向手；手离远后自动回到头部。
  - 视频帧只在本机处理；只发送归一化坐标、置信度与手部面积，不把图像交给大模型。

### ESP32 固件

- `hardware/esp32_s3_mypet/esp32_s3_mypet.ino`
  - 10 Hz 发送融合后的 JSON 事实。
  - 独立 FreeRTOS 任务连续采集 INMP441，并以 20 ms PCM16 分片发送到 UDP `27845`。
  - ToF 采用中心四区平均并滤波。
  - MPR121 第一版合并成布尔触摸。
  - INMP441 同时输出归一化 RMS 和完整语音流；外壳装好后还需校准噪声底和增益。

## 大模型可选动作

模型输出必须是以下动作之一，Unity 会再次验证：

| 动作键 | 现有反馈 |
| --- | --- |
| `natural_stand` | 自然站立 |
| `lie_down` | 坐下后趴下 |
| `sleep` | 休息到睡眠序列 |
| `walk` / `run` | 按现有位移系统移动 |
| `jump` | 跳跃 |
| `name_response` | 名字反应，睡眠时先醒来 |
| `direction_attention` | 根据人脸左右位置选择转身 |
| `turn_left` / `turn_right` | 使用现有同步地面转身 |
| `approach_listening` | 靠近并进入倾听 |
| `welcome_home` | 跑近欢迎后倾听 |
| `quiet_companion` | 缓慢靠近并安静陪伴 |
| `tired_sleep` | 疲倦到睡眠序列 |
| `peek_checkin` | 探头确认 |
| `special_moment` | 特殊情境动作 |
| `eat` / `drink` | 进食/饮水 |
| `wake` | 醒来并恢复待机 |
| `stop` | 中止移动并稳定站立 |
| `no_op` | 保持当前状态 |

这一层不会接受“播放某个 Animator state”“旋转某根骨骼”等内容。

## 当前传感器反馈规则

| 事实/事件 | 离线回退动作 | 大模型可根据性格调整 |
| --- | --- | --- |
| 主人接近 | `approach_listening` | 谨慎性格可先 `direction_attention` |
| 主人较久后回来 | `welcome_home` | 低精力时可改温和靠近 |
| 主人离开 | `peek_checkin` | 随后由自主系统恢复待机 |
| 呼叫名字 | `name_response` | 连续呼叫仍由现有状态机增强 |
| 突发声音 | `direction_attention` | 高谨慎时更警觉 |
| 单次触摸 | `quiet_companion` | 高精力可选更活跃回应 |
| 快速双触 | `jump` | 安静性格可改名字反应 |
| 挥手 | `name_response` | 可保持原地回应 |
| 招手 | `approach_listening` | 靠近并倾听 |
| 停止手势 | `stop` | 立即停止，绕过普通动作冷却 |

头部与手部连续跟随不经过大模型：摄像头位置以 12 Hz 进入 Unity，本地插值控制头颈。附近的手优先于头部，手离开后回到头部；这条链路延迟更低且不会产生 API 成本。

## 运行方法

### 1. 先运行纯模拟版本（不需要硬件或 API）

在 Unity 编辑器打开 `My project/Assets/MyPetDemo/Pet14Demo.unity` 并点击 Play，或启动已构建的程序。随后在项目根目录打开 PowerShell：

```powershell
python .\tools\mypet_llm_gateway.py --demo --no-api
```

模拟流程会依次产生：离开、接近、呼名、触摸和再次离开。Unity 左下方会显示 `LLM Bridge` 状态，控制台日志包含 `MYPET_LLM_PLAN_ACCEPTED`。如需使用已构建程序，可先运行 `artifacts/demo/MyPetInteractionDemo.exe`，再启动网关。

### 2. 启用实时中文语音与国产大模型

安装实时 WebSocket 依赖：

```powershell
python -m pip install -r .\tools\requirements-mypet-live.txt
```

仅在当前 PowerShell 会话设置密钥和北京地域的工作空间专属地址：

```powershell
$env:DASHSCOPE_API_KEY='你的阿里云百炼API Key'
$env:DASHSCOPE_BASE_URL='https://你的WorkspaceId.cn-beijing.maas.aliyuncs.com/compatible-mode/v1'
.\tools\start_mypet_live.ps1 -LogPartialTranscripts
```

API Key 与 Base URL 必须属于同一地域和业务空间。不要把密钥写进 C#、Arduino、JSON 或提交到版本库。行为模型仍使用严格 JSON Object 输出，并经过本地动作白名单校验。触摸、停止等直接反馈继续使用低延迟本地规则；完整语音句子交给 Qwen3.7-Flash 结合性格与传感器状态决定动作。

不需要观察实时中间识别文字时，去掉 `-LogPartialTranscripts`；这不会关闭 ASR，只会减少控制台输出。

如果以后需要临时切回 OpenAI：

```powershell
$env:MYPET_LLM_PROVIDER='openai'
$env:OPENAI_API_KEY='你的OpenAI API Key'
$env:MYPET_LLM_MODEL='gpt-6.2-sol'
python .\tools\mypet_llm_gateway.py --demo
```

### 3. 接入 Brio 90

```powershell
python -m pip install -r .\tools\requirements-mypet-live.txt
.\tools\start_mypet_camera.ps1 -Camera 0 -Preview
```

如果 `0` 不是 Brio 90，依次试 `-Camera 1`、`2`。预览中绿色框为头部，黄色框为普通手部，红色框及 `PET TARGET: HAND` 表示手已进入优先注视范围。确认后可去掉 `-Preview`，减少显示开销。

默认进入阈值是手部框占画面的 `3.5%`。如果离摄像头较远仍希望触发，可降低为：

```powershell
.\tools\start_mypet_camera.ps1 -Camera 0 -HandNearArea 0.02 -Preview
```

单目摄像头无法直接得到真实厘米距离，因此这里使用手部表观面积估计远近，并用更低的退出阈值避免头部/手部之间反复跳变。

### 4. 接入 ESP32-S3

1. Arduino IDE 安装 ESP32 board package。
2. 安装 `Adafruit MPR121` 与 `SparkFun VL53L5CX` 库。
3. 在固件中填写 `WIFI_SSID`、`WIFI_PASSWORD` 和电脑局域网 IP `GATEWAY_IP`。
4. 按接线图接线并先逐个传感器测试，再全部连接。
5. Windows 防火墙只允许专用网络上的 UDP `27844` 和 `27845` 入站；`27842/27843` 保持本机通信。
6. 启动网关后打开串口监视器，应看到每 100 ms 一条 `sensor_frame` JSON；网关应显示 `INMP441 PCM16 input` 和 `[asr] connected`。
7. 对麦克风说“皮蛋，过来”，应先看到 `[asr] final: 皮蛋，过来`，随后看到 `event=voice_command` 和 Unity 接受的动作计划。

如需先排除 API 问题、单独验证 INMP441 原始音频，可暂时关闭网关并运行：

```powershell
python .\tools\mypet_audio_monitor.py --seconds 10 --record .\tmp\inmp441-test.wav
```

正常情况下约收到 `50 packets/s` 和 `16000 samples/s`。对着麦克风说话时 `rms_peak` 应明显升高，并生成可播放的 WAV 文件。监听器与网关不能同时占用 `27845` 端口。

## 性格提示词如何工作

`config/pet_personality.json` 有两层：

1. `traits` 是可计算的连续参数，后续可由互动历史缓慢变化。
2. `style` 与 `additional_system_prompt` 描述行为偏好，但不能扩大动作白名单。

例如把谨慎度提高、精力降低：

```json
{
  "traits": {
    "energy": 0.3,
    "caution": 0.8
  },
  "additional_system_prompt": "陌生或低置信度输入先观察，不立即跑近；夜间优先安静陪伴。"
}
```

即使系统提示词要求不存在的动作，网关和 Unity 都会把它拒绝或降级为 `no_op`。

## 下一阶段建议

1. 在实际外壳中校准 INMP441 噪声底、ToF 近/远阈值和触摸灵敏度。
2. 把名字检测放在电脑端的本地语音/VAD 模块，不上传连续原始音频。
3. 用 MediaPipe 或更稳定的人脸/手势模型替换当前 OpenCV 基础检测，保持相同 UDP 数据格式。
4. 为网关加入 30–60 秒的短期事件摘要；不要把所有原始帧发送给大模型。
5. 加入用户可见的隐私状态：摄像头/麦克风启用灯、暂停感知按钮、日志清除按钮。
6. 硬件稳定后再把 `pet_personality.json` 与情绪模型合并，形成长期但有限的性格变化。

