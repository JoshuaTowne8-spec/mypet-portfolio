# MyPet 猫咪 Living Behavior 交互 Demo

## 运行

交互体验版请双击本目录中的 `MyPetInteractionDemo.exe`。请保留
`MyPetInteractionDemo_Data`、`UnityPlayer.dll` 等同目录文件；只复制 EXE 无法运行。
完整的按键、鼠标、自动流程与后续硬件映射见 `INTERACTION_DEMO_GUIDE.md`。

`MyPetAlive.exe` 是此前的传感器 FSM 调试版，仍保留用于对照。

- 左侧按钮：触发14项标准动作和10项扩展 Animalia 动作。
- 鼠标在模型区域拖动：旋转视角。滚轮：缩放。空格：回到自然站立。
- 趴下、睡眠、安静陪伴、疲倦入睡等保持姿势；跳跃、呼名反应、欢迎回家等短动作结束后回到站立。
- `A`：切换自主行为模式。`N`：呼叫名字。`H`：触发欢迎回家。
- 精力、兴奋、注意力滑杆会影响自主行为选择，也可以手动调整。
- 环境事件按钮包括呼叫名字、主人靠近、欢迎回家、安静陪伴、睡觉、唤醒、进食和饮水。
- 右侧 `Perception · Hardware Bridge` 面板用于模拟 ToF、麦克风、触摸和摄像头输入，并显示多模态融合置信度与有限状态机决策。
- 完整硬件、UDP 与 MediaPipe 对接协议见同目录 `HARDWARE_INTEGRATION.md`。

Unity 工程场景：`My project/Assets/MyPetDemo/Pet14Demo.unity`。打开后按 Play，也可通过菜单 `MyPet > Build Expanded Pet Demo` 重新生成场景和动作控制器，再使用 Unity 的 Build Profiles 构建 Windows 版本。

## 贴图版模型

- 可直接拖入 Unity 场景的模型：`My project/Assets/MyPetDemo/MyPetCatTextured.prefab`
- 原猫 4096px UV 图集：`My project/Assets/MyPetDemo/Cat_BaseColor.jpeg`
- 模型材质：`My project/Assets/MyPetDemo/DemoCatTextured.mat`
- 双面贴图着色器：`My project/Assets/MyPetDemo/MyPetDoubleSidedTexture.shader`

Prefab 已将24项动作 Animator、原猫贴图与模型绑定在一起。着色器采用双面、不受损坏法线阴影影响的贴图显示方式，用于避免高密度扫描网格在脸部和胸前出现黑块；眼睛、鼻口、毛色、尾纹及四肢纹理均来自原始 UV 图集，而不是单色材质。

## 动作映射

所有动画均烘焙到 `Animalia_Fitted_Cat_Rig`，目标猫模型为 `Target_Cat_Mesh`。复合项也各自保存为一个独立 AnimationClip。源片段均来自本地 Animalia Cat 动作库的 InPlace FBX。

| # | 标准动作 | 当前版本 | Animalia 源片段 | 性质 |
|---|---|---|---|---|
| 1 | Natural Stand | Balanced stand | Stand_00 | 循环 |
| 2 | Lying Down | Gentle lie down | Stand→Sitting、Sitting→Lying、Lying_00 | 组合，保持末姿 |
| 3 | Sleeping | Curled sleep | Sleeping_V1_01 | 循环 |
| 4 | Walking | Natural walk | Loco_Walk | 原地循环 |
| 5 | Running | Natural run | Loco_Run | 原地循环 |
| 6 | Jumping | Standing jump | Jump_Stand | 单次 |
| 7 | Name Response | Head turn | Stand_03_LookAround 前段 | 单次 |
| 8 | Directional Attention | Look around | Stand_03_LookAround | 循环 |
| 9 | Approach → Listening | Walk and attend | WalkStart、Loco_Walk、WalkEnd、LookAround | 组合，保持末姿 |
| 10 | Welcome Home | Excited greet | Loco_Run、Jump_Stand、Stand_00 | 组合，单次 |
| 11 | Quiet Companion | Sit nearby | Stand→Sitting、Sitting_00 | 组合，保持末姿 |
| 12 | Tired → Sleep | Settle to sleep | Stand→Sitting、Sitting→Lying、Lying→Sleeping_V2、Sleeping_V2_01 | 组合，保持末姿 |
| 13 | Peek & Check-in | Short glance | Stand_03_LookAround 中段 | 单次 |
| 14 | Special Moments | Playful scratch | Action_Scratching | 单次示例 |

前 14 项与新增的 10 项动作现已统一收录在扩展版文件中。详细帧范围、长度和源片段见 `../retarget/pet24/manifest.json`；可在 `../retarget/pet24/MyPet_Cat_Expanded_Actions.blend` 中检查 24 个独立 Action。Unity 使用 `My project/Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx`。

## 扩展 Animalia 动作

| # | 动作 | 用途 |
|---|---|---|
| 15 | Relaxed Stand | 长时间待机变化 |
| 16 | Alert Stand | 注意到环境时的警觉站立 |
| 17 | Slow Walking | 谨慎靠近或低精力移动 |
| 18 | Trotting | 介于步行和跑动之间的移动速度 |
| 19 | Sneaking | 潜行、谨慎探索 |
| 20 | Turn Left 90° | 原地左转 |
| 21 | Turn Right 90° | 原地右转 |
| 22 | Eating | 食物事件 |
| 23 | Drinking | 饮水事件 |
| 24 | Wake & Rise | 从睡眠坐起并恢复站立 |

扩展版 Blender 文件：`../retarget/pet24/MyPet_Cat_Expanded_Actions.blend`。
扩展版清单：`../retarget/pet24/manifest.json`。
Unity 使用：`My project/Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx`。

## 当前行为逻辑

自主模式会根据三个连续参数选择动作：低精力进入睡眠，高兴奋选择跑、跳、欢迎或小跑，高注意力选择观察、警觉或转向，其余时间使用自然站立、放松站立、短暂查看、抓挠和转向作为待机变化。按钮事件会先修改内部状态，再触发对应动作，而不是只播放一个孤立 Clip。

## 已知范围与后续工作

1. 本 Demo 提供手动触发与动作预览。呼名、主人方位、回家检测、天气、生日和作息触发尚未接入传感器或行为状态机。
2. `Directional Attention` 目前是固定的左右观察动画，尚未按主人真实方位驱动头、耳、眼。
3. `Tired → Sleep` 有坐下、趴下、入睡过程；库中没有匹配本猫的打哈欠片段，因此没有假造哈欠。
4. `Special Moments` 以抓挠为示例。天气、节日和生日需要后续各选一个合适版本并接入情境触发。
5. Custom Pose、Custom Response、Custom Moment 在界面中标为下一阶段。视频上传、动作提取、重定向与审核流程尚未实现。
6. 原模型颈部和腹部仍有网格破面，用户本轮要求暂缓修复。当前 FBX 网格约 96 万顶点，正式应用前还需做减面和性能测试。
7. Walk/Run 使用 InPlace 动画，Demo 中原地播放；正式应用的实际位移需要由角色控制器和行为状态机驱动。

建议先在 Unity Play 模式逐项审核 24 个动作，记录每项的姿势、足底、颈部、转场问题。确认版本后，将选择结果作为宠物配置保存；作息、性格和事件触发作为独立行为配置处理。之后再接入视频自定义动作生成与人工审核。
