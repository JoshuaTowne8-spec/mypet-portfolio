# MyPet 可交互体验 Demo

## 运行

双击 `MyPetInteractionDemo.exe`。必须保留同目录的
`MyPetInteractionDemo_Data`、`MonoBleedingEdge`、`UnityPlayer.dll` 等文件。

推荐先点击右侧 **一键自动演示**，它会依次展示：离开、靠近、呼名、方向
跟随、挥手、触摸、安静陪伴、疲倦入睡、唤醒和特殊时刻。再次点击可暂停。

界面顶部会持续显示四层信息：

1. 输入来源：当前由哪个模拟输入触发；
2. 感知：未来传感器应输出的事实；
3. 理解：行为系统赋予事件的含义；
4. 回应：宠物正在执行的动作与状态。

## 键盘和鼠标

| 输入 | 体验事件 |
|---|---|
| `A` / `L` | 用户靠近 / 离开 |
| `N` | 呼叫名字；6 秒内连续呼叫会逐步增强反应 |
| `V` / `U` | 突发声音 / 未识别语音 |
| `1`–`7` | 挥手、招手、停止、指左、指右、手靠近、手撤回 |
| `Q` | 安静陪伴 |
| `Z` / `X` | 疲倦入睡 / 唤醒 |
| `M` | 特殊时刻 |
| `F1` | 开关一键自动演示 |
| `R` | 复位到自然站立 |
| 地面右键 | 转向目标并实际行走过去，抵达前减速 |
| `Shift` + 地面右键 | 跑向目标，接近后降为行走并停止 |
| 模型区域单击 / 长按 / 双击 | 短触摸 / 持续触摸 / 双触摸 |
| 鼠标停在画面左或右侧约 1 秒 | 模拟用户方位与视线跟随 |
| 鼠标拖动 / 滚轮 | 旋转视角 / 缩放 |

右侧按钮还可以直接触发全部 14 项标准动作、进食、饮水和连续触摸。

## 已实现的体验逻辑

- 离开一段时间后再次靠近，会从普通警觉升级为欢迎回家。
- 呼名不是每次重复同一动作：耳眼注意 → 明显转头 → 完整靠近倾听。
- 短触摸、长触摸、双触摸和连续触摸分别映射为放松、陪伴、玩耍和跳跃。
- 方向目标会触发左/右转身；手靠近会先警觉，撤回后短暂跟随再放松。
- 突发声音会先警觉再寻找声源；无法理解的语音会探头观察。
- 无互动时会自主探头确认，随后进入安静陪伴；离开且低刺激时可进入睡眠。
- 疲倦到睡眠、唤醒到待机等复合行为由短动作队列完成，而不是瞬间切换。

## 位移与动作过渡

- Animalia 的原地行走/跑动动画现在会驱动角色根节点产生真实世界位移。
- 已按当前 FBX 的坐标系将本地 `-X` 定义为猫的视觉前方，保证模型面朝实际移动方向。
- 靠近、欢迎回家、招手、安静陪伴、行走和跑动均会先转向目标，再移动。
- 跑动在接近目标时自动降为行走，随后根据制动距离减速并稳定停止。
- `3 / Open Palm` 会打断当前导航，但先执行短距离制动，不会原地瞬停。
- 地面投射会维持角色的初始脚底高度；简单球形探测会绕开场景碰撞体。
- 摄像机平滑跟随角色根节点，移动时不会把宠物甩出画面。
- 站立→坐下→趴下→睡眠，以及睡眠→醒来→站立，已使用现有动画片段排成过渡链。

当前是适合交互原型的轻量运动控制器，并非完整 NavMesh。后续加入真实房间、
复杂家具或多层地面时，再把目标规划替换为 Unity NavMesh；上层体验事件无需改动。

## 下一阶段替换为真实输入

体验层入口是 `PetExperienceDemo.Dispatch(InteractionEvent, source)`。真实硬件只需
把识别结果转换为相同事件，不需要修改动画和状态编排：

| 设备/算法 | 输出事件示例 |
|---|---|
| VL53L5CX | `Approach`、`Leave`、`HandApproach`、`HandWithdraw` |
| Logitech Brio 90 / 树莓派摄像头 + MediaPipe | `Wave`、`Beckon`、`OpenPalm`、`PointLeft`、`PointRight` |
| INMP441 + 唤醒词/音量检测 | `CallName`、`SuddenSound`、`UnknownSpeech` |
| MPR121 | `ShortTouch`、`LongTouch`、`DoubleTouch`、`RepeatedTouch` |
| 时间与应用配置 | `TiredToSleep`、`Wake`、`SpecialMoment` |

第一轮真实硬件联调应保持本 Demo 的键盘/鼠标入口，这样能区分“识别错误”和
“动作逻辑错误”。确认传感器稳定后，再把模拟控件标记为开发者模式。

## Unity 工程位置

- 场景：`My project/Assets/MyPetDemo/Pet14Demo.unity`
- 体验编排：`My project/Assets/MyPetDemo/PetExperienceDemo.cs`
- 传感器抽象：`My project/Assets/MyPetDemo/PetSensorHub.cs`
- 动画播放器：`My project/Assets/MyPetDemo/Pet14DemoController.cs`
- 真实位移控制：`My project/Assets/MyPetDemo/PetLocomotionController.cs`
- 构建菜单：`MyPet > Build Interaction Experience Demo`

