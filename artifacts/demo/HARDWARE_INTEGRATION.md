# MyPet 硬件与视觉接入说明

当前 Demo 已经把传感器输入、融合判断、行为状态机和动画播放拆成独立层。没有硬件时可以使用右侧模拟面板；接入硬件后不需要修改动画或 FSM。

## 数据流

`ToF / 麦克风 / 触摸 / 摄像头` → `PetSensorHub` → `PetBehaviorBrain` 多模态融合 → FSM → 24 项动画。

## Unity 内直接接入

硬件插件可以在主线程调用：

```csharp
sensorHub.SubmitToF(0.72f, "vl53l1x");
sensorHub.SubmitMicrophone(0.81f, nameDetected: true, detectedNameConfidence: 0.94f, source: "wake-word");
sensorHub.SubmitTouch("head", 0.9f, "capacitive-touch");
sensorHub.SubmitFaceTarget(true, normalizedX: -0.35f, normalizedY: 0.1f, confidence: 0.96f, source: "mediapipe");
```

摄像头坐标范围为 `-1..1`，画面中心是 `(0, 0)`，左侧为负 x，右侧为正 x。

## UDP 接入

运行时点击右侧 `UDP：已关闭` 开始监听，默认端口 `27842`。每个 UDP 数据报是一条 UTF-8 JSON：

```json
{"type":"tof","distance":0.72}
{"type":"microphone","level":0.81,"nameDetected":true,"confidence":0.94}
{"type":"touch","zone":"head","strength":0.9}
{"type":"face","detected":true,"x":-0.35,"y":0.1,"confidence":0.96}
{"type":"leave"}
```

ESP32、树莓派、Python 或独立的 MediaPipe 进程都可以发送这些数据。正式部署时建议仅绑定本机或可信局域网，并给数据包增加设备 ID、序号和签名。

也可以使用启动参数：`MyPetAlive.exe --sensor-udp --sensor-port 27842`。使用 `--sensor-demo` 会自动循环模拟“靠近 → 呼名 → 左右注视 → 触摸 → 离开”，适合无硬件验收。

项目内置测试发送器 `tools/send_mypet_sensor.ps1`。例如 Demo 开启 UDP 后运行：

```powershell
.\tools\send_mypet_sensor.ps1 -Event approach
.\tools\send_mypet_sensor.ps1 -Event name
.\tools\send_mypet_sensor.ps1 -Event face-left
.\tools\send_mypet_sensor.ps1 -Event touch-head
```

## MediaPipe 人脸关键点

1. 摄像头帧进入 MediaPipe Face Landmarker。
2. 取人脸框或鼻尖关键点中心，转换为 `-1..1` 坐标。
3. 使用检测置信度作为 `confidence`。
4. 直接调用 `SubmitFaceTarget`，或发送 `type=face` 的 UDP JSON。
5. 当前版本会将左右偏移转换为左转/右转动画，并显示注视目标；下一阶段可把该目标进一步绑定到头、眼、耳独立动画层。

## 当前 FSM

- `Sleeping`：作息时间或低精力且无人时进入睡眠。
- `Resting`：长时间无互动时安静陪伴。
- `Idle`：自然站立、放松站立、短暂观察。
- `Alert`：检测到靠近、声音或人脸。
- `Listening`：检测到名字。
- `Orienting`：目标在左右方向时转身。
- `Greeting`：长时间离开后再次检测到主人。
- `Engaged`：触摸反馈。
- `Eating / Drinking`：预留给食物和饮水硬件事件。

## 下一步硬件信息

真正接设备时需要明确：ToF 型号与串口/USB 协议、麦克风是否在设备端完成唤醒词识别、触摸区域数量、摄像头由 Unity 还是独立进程读取、硬件运行在 Windows/树莓派/ESP32 中的哪一端。
