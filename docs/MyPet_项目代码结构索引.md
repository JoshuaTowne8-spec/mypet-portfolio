# MyPet 项目代码结构索引

本文档对应总体结构图 `docs/layout/mypet-system-architecture-1800x1400.svg`，以当前仓库中的实际代码为准。

## 1. 总体运行链

```text
ESP32-S3 传感器 ─┐
                  ├─ UDP 27844/27845 ─→ Python 网关 ─┬─ UDP 27842：完整 sensor_frame
USB 摄像头 ──────┘                                  └─ UDP 27843：action_plan
                                                              ↓
Unity：感知标准化 → 本地/云端行为路由 → 事件优先级仲裁 → 互动编排
                                                              ↓
       动作播放 + 位移/转身 + 头部注视 + 微动作 + 情绪状态更新
                                                              ↓
                        1280×720 投影输出 / 第二屏 / 全息盒
```

## 2. 硬件采集层

- `hardware/esp32_s3_mypet/esp32_s3_mypet.ino`
  - MPR121：触摸和触摸强度。
  - VL53L5CX：主人靠近、附近和离开的距离信息。
  - INMP441：声音 RMS；同时以 16 kHz PCM16 音频包发送给实时 ASR。
  - UDP 27844：传感器 JSON；UDP 27845：音频流。

## 3. Python 本地中间层

- `tools/mypet_llm_gateway.py`
  - 运行时总入口；合并 ESP32、摄像头和语音输入。
  - 将完整传感器帧发往 Unity 27842。
  - 通过 Qwen 行为模型或本地规则生成白名单 `action_plan`，发往 Unity 27843。
  - 同一时刻只保留最高优先级/最新事件，防止动作堆积。
- `tools/mypet_camera_bridge.py`
  - MediaPipe 头部/人脸和手部识别。
  - 手靠近时输出手部坐标；否则输出主人头部坐标。
- `tools/mypet_audio_protocol.py`
  - 校验并解码 ESP32 PCM16 UDP 音频包。
- `tools/mypet_qwen_asr.py`
  - Qwen 流式中文 ASR；最终句形成语音命令，中间转写只显示。
- `tools/mypet_audio_monitor.py`
  - 离线检查包速率、丢包、RMS 和 WAV 录音。
- `tools/start_mypet_live.ps1` / `tools/start_mypet_camera.ps1`
  - 启动网关与摄像头桥接。
- `tools/send_mypet_sensor.ps1`
  - 不接硬件时模拟传感器和呼名事件。

## 4. Unity 感知与输入层

- `PetSensorHub.cs`
  - 监听 27842；把原始帧标准化为 Touch、Approach、Leave、Sound、HandFocus 等事件。
  - 管理防抖、阈值、置信度、数据新鲜度和设备在线状态。
- `PetLLMActionBridge.cs`
  - 监听 27843；只接受白名单动作，丢弃过期或非法计划。
- `PetSensorBehaviorRouter.cs`
  - 云端计划优先；若网关未在等待时间内返回，则执行本地规则回退。
- `PetOwnerTargetProvider.cs`
  - 将摄像头归一化坐标映射到 Unity 注视目标。
  - 附近手部优先于头部；摄像头丢失后才允许回退。
- `PetRuntimeProfile.cs`
  - 运行时性格、作息、阈值与配置持久化。

## 5. Unity 决策与互动编排层

- `PetDecisionCoordinator.cs`
  - 系统主仲裁器；按优先级、有效期和时间新旧选择一个事件。
  - 同级新事件淘汰旧事件，避免动作结束后补播过期指令。
- `PetExperienceDemo.cs`
  - 把语义事件翻译成单动作或动作序列。
  - 统一调用位移、转身、注视、微动作和动画控制器。
- `PetEmotionModel.cs`
  - 保存精力、兴奋、注意、亲密、好奇和打扰程度等会话状态。
  - 接收互动结果并影响后续行为倾向。
- `PetBehaviorBrain.cs`
  - 旧版传感器状态机，仅作 Demo/兼容代码保留；当前场景 `fsmEnabled = false`。

## 6. Unity 身体执行层

- `Pet14DemoController.cs`
  - Animator 与动作目录入口；播放模型动作并报告完成状态。
- `PetLocomotionController.cs`
  - 真实位移、加减速、停止、目标点和 PetBox 范围约束。
- `PetGroundTurnController.cs`
  - 原地/指令转身，协调根节点旋转和落脚位置。
- `PetAttentionController.cs`
  - 颈部、头部程序化注视；在移动、转身或特殊动作期间控制混合权重。
- `PetMicroMotionController.cs`
  - 呼吸、尾巴、轻微观察、舔舐、抖毛和哈欠等微动作。
- `PetBoxFrameController.cs`
  - 固定正面视窗、矩形地面边界和角色归位。
- `PetDemoOrbitCamera.cs`
  - 编辑器/调试相机；正式投影中关闭鼠标控制。

## 7. 角色资产与离线制作

- 当前主角色资产：
  - `My project/Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx`
  - `My project/Assets/MyPetDemo/expanded_manifest.json`（57 项动作）
  - `My project/Assets/MyPetDemo/Pet14.controller`
- 主要 Blender 构建入口：`tools/blender_build_pet14.py`
- 修复与检查脚本按职责分组：
  - 骨架/映射：`blender_prepare_retarget_scene.py`、`blender_rebuild_animalia_target.py`、`blender_validate_mapping_motion.py`
  - 蒙皮：`blender_fix_chest_skin.py`、`blender_repair_neck_skin.py`、`blender_analyze_target_weights.py`
  - 步态/接地：`blender_finalize_cat_gait.py`、`blender_fix_cat_foot_contact.py`、`blender_rework_cat_gait.py`
  - 动作烘焙：`blender_bake_axis_corrected_actions.py`、`blender_fix_source_actions.py`
  - 预览/审查：`blender_render_mapping_previews.py`、`blender_review_video.py`、`blender_target_review.py`

## 8. Unity Editor 构建与验证

- `Editor/Pet14DemoBuilder.cs`
  - 读取 57 动作清单，构建 Animator、场景组件和组件引用。
- `Editor/PetDecisionValidation.cs`
  - 验证统一仲裁链、优先级和关键场景配置。
- `Editor/PetRigAudit.cs`
  - 输出骨架、网格、蒙皮权重和 BlendShape 审查信息。
- `Editor/TurnMotionAnalyzer.cs`
  - 检查转身动画的根运动和旋转数据。

## 9. 呈现与发布

- `PetHologramOutput.cs`
  - 黑底、1280×720、16:9 和 88% 安全区输出。
- `My project/Assets/MyPetDemo/Pet14Demo.unity`
  - 当前完整运行场景。
- `artifacts/projection/MyPetProjection.exe`
  - Windows 投影程序；与同目录 Data、MonoBleedingEdge 和 UnityPlayer.dll 一起运行。

## 10. 自动测试

- `tools/test_pet_gateway_decisions.py`：网关事件、优先级、动作白名单和回退策略。
- `tools/test_mypet_camera_bridge.py`：摄像头坐标、头部/手部目标和近手逻辑。
- `tools/test_mypet_live_audio.py`：音频包协议与实时音频链。

