# 每只宠物的智能体产品结构

## 1. 智能体在产品中的位置

完整数字宠物由五个部分组成：

| 部分 | 类比 | 负责内容 | 主要输出 |
|---|---|---|---|
| 宠物档案 | 经历与性格 | 素材、问卷、历史反应、习惯和声音 | `PetProfile` |
| 数字形象工作室 | 身体制作 | 3D 模型、纹理、骨架和动作适配 | `AvatarVersion` |
| 宠物智能体 | 大脑 | 理解事件、读取状态、选择反应和组织动作 | `ActionPlan` |
| PetBox 运行端 | 身体与感官 | 麦克风、距离、触摸、动画、声音和投影 | `RuntimeSession` |
| 商户运营后台 | 维护体系 | 异常处理、资产授权、设备和售后 | 工单与配置 |

```mermaid
flowchart LR
    DATA[宠物档案] --> AGENT[每只宠物的 PetAgent]
    AVATAR[模型/骨架/动作/声音] --> AGENT
    INPUT[呼名/指令/靠近/触摸/时间] --> AGENT
    AGENT --> PLAN[动作计划 ActionPlan]
    PLAN --> BOX[PetBox 执行]
    BOX --> EVENT[互动结果]
    EVENT --> MEMORY[短期互动记忆]
    MEMORY --> AGENT
    USER[主人 App 设置] --> AGENT
```

每只宠物拥有独立的 `PetAgent`。它不等于为每只宠物训练一个独立大模型，而是为每只宠物保存独立的档案、行为规则、当前状态、记忆和已发布版本。

## 2. 智能体的六层结构

### 2.1 输入层：发生了什么

智能体接收统一事件：

```text
owner.name_call
owner.command
owner.approach
owner.leave
owner.touch_head
owner.touch_back
app.manual_trigger
schedule.active_time
schedule.sleep_time
system.idle_timeout
device.network_changed
```

事件可以来自小程序按钮、PetBox 麦克风、距离传感器、触摸传感器或定时器，并统一转换成：

```json
{
  "eventId": "evt_001",
  "petId": "pet_001",
  "type": "owner.name_call",
  "value": "豆豆",
  "confidence": 0.93,
  "source": "petbox.microphone",
  "occurredAt": "2026-10-09T19:30:12+08:00"
}
```

### 2.2 个体档案层：它通常是什么样

智能体只读取已经确认的数据：

- 名字和昵称；
- 物种、品种和年龄阶段；
- 主人确认的互动反应；
- 睡眠、活动和陪伴时间；
- 常见动作与不会做的动作；
- 自己的声音素材；
- 活跃程度和反应速度；
- 当前可用模型、动作和设备能力。

素材分析的原始推测不能直接变成长期档案，必须经过主人确认或明确标记为低置信度候选。

### 2.3 状态层：它现在正在做什么

运行状态保持有限且可解释：

```text
SLEEPING
IDLE
OBSERVING
NOTICE
APPROACHING
RESPONDING
PLAYING
RESTING
COOLDOWN
OFFLINE
```

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Notice: 呼名/指令/靠近
    Notice --> Responding: 找到个体反应
    Notice --> Observing: 没有个体反应
    Responding --> Playing: 连续互动
    Responding --> Cooldown: 动作完成
    Playing --> Cooldown: 互动结束
    Observing --> Idle: 超时
    Cooldown --> Idle: 冷却完成
    Idle --> Sleeping: 到达睡眠时间
    Sleeping --> Notice: 高优先级事件
```

### 2.4 决策层：这次应该怎样回应

决策器按顺序处理：

1. 检查设备和动作是否可用。
2. 检查当前状态是否允许响应。
3. 处理事件优先级和冲突。
4. 查找这只宠物的已确认反应。
5. 查找对应动作序列和声音。
6. 根据频率、冷却和近期重复情况选择变化。
7. 没有个体数据时使用安全的公共行为。
8. 输出可执行的 `ActionPlan`。

事件优先级：

```text
系统安全/设备错误
> 主人直接指令
> 呼名
> 主人靠近或触摸
> 作息事件
> 自主闲置动作
```

大模型可以辅助理解自然语言或生成候选行为，但不能直接操作 Animator。正式动作必须经过动作目录、状态和安全规则检查。

### 2.5 动作规划层：把反应变成表演

智能体输出结构化计划：

```json
{
  "planId": "plan_001",
  "petId": "pet_001",
  "triggerEventId": "evt_001",
  "intent": "respond_to_name",
  "steps": [
    {"motion": "ear_alert", "durationMs": 450},
    {"motion": "head_raise", "durationMs": 900},
    {"motion": "turn_to_owner", "durationMs": 700},
    {"motion": "walk_forward_short", "durationMs": 1800}
  ],
  "sound": "doudou_bark_01",
  "gazeTarget": "owner",
  "cooldownMs": 8000,
  "fallback": "look_at_owner"
}
```

`ActionPlan` 只能引用已经登记并与当前骨架兼容的动作。

### 2.6 记忆层：避免每次都像第一次

#### 短期运行记忆

- 最近几次事件；
- 最近播放过的动作；
- 当前互动持续时间；
- 主人是否仍在附近；
- 当前冷却时间；
- 设备本次运行状态。

短期记忆可以保存在设备端，断电或会话结束后按规则清理。

#### 长期确认记忆

- 主人确认的典型反应；
- 用户修改后的动作选择；
- 喜欢的陪伴时间；
- 明确禁止的动作或声音；
- 用户主动保存的偏好。

长期记忆必须可以在 App 中查看、修改和删除。系统不能把一次偶然互动自动解释成宠物永久性格。

## 3. 用户端智能体设置

智能体入口位于：

```text
我的宠物 → 宠物智能体
```

用户看到的是行为设置，不展示模型温度、Prompt、Token 等技术参数。

### 智能体概览

- 当前启用的智能体版本；
- 今天的状态和最近互动；
- 已学会的呼名、指令和靠近反应；
- 模型、动作、声音和 PetBox 同步状态；
- “测试它的反应”主按钮。

### 主人互动

按呼名、特殊指令、主人靠近、主人离开和触摸编辑。每项显示历史典型反应、动作序列、声音、反应速度、出现频率、冷却时间和启用状态。

### 日常习惯

- 睡觉和醒来时间；
- 活跃时间段；
- 待机、观察、理毛或玩耍的频率；
- 长时间无人互动后的行为；
- 夜间安静模式；
- 不希望出现的动作。

### 表现风格

用户调整少量易懂参数：

```text
安静 ←→ 活跃
慢热 ←→ 迅速回应
独处 ←→ 喜欢靠近
动作克制 ←→ 动作明显
较少发声 ←→ 经常发声
```

这些参数只影响公共动作选择、概率和速度，不能覆盖主人确认的关键行为。

### 记忆与隐私

- 查看已保存的个体反应和互动摘要；
- 保存或删除一条偏好；
- 清除短期记忆；
- 决定是否允许云端保存互动记录；
- 管理设备端麦克风和传感器权限。

### 测试与发布

模拟呼名、靠近、离开、特殊指令、睡眠时间、连续呼叫和设备离线。用户确认后发布新的 `PetAgentVersion`，同步到 Web 预览和 PetBox。

## 4. 每只宠物智能体的数据结构

### PetAgent

```json
{
  "id": "agent_001",
  "petId": "pet_001",
  "activeVersionId": "agent_version_003",
  "status": "active"
}
```

### PetAgentVersion

```json
{
  "id": "agent_version_003",
  "petId": "pet_001",
  "profileVersionId": "profile_005",
  "avatarVersionId": "avatar_004",
  "behaviorPolicyVersionId": "policy_003",
  "motionMappingVersionId": "mapping_006",
  "runtimeConfigVersionId": "runtime_003",
  "publishedAt": "2026-10-09T20:00:00+08:00"
}
```

### BehaviorRule

```json
{
  "trigger": {"type": "owner.command", "value": "坐下"},
  "conditions": {
    "allowedStates": ["IDLE", "NOTICE", "OBSERVING"],
    "minimumConfidence": 0.8
  },
  "response": {
    "motionSequence": ["look_at_owner", "sit_down", "sit_idle"],
    "soundProbability": 0.15
  },
  "cooldownMs": 5000,
  "priority": 80
}
```

## 5. 智能体运行位置

采用云端配置、设备执行的混合结构。

### 云端负责

- 保存宠物长期档案；
- 从历史素材生成候选反应；
- 生成和发布智能体配置版本；
- 可选的自然语言理解；
- 用户跨设备同步；
- 汇总经过授权的互动记录。

### PetBox 本地负责

- 名字和固定指令识别；
- 距离和触摸事件；
- 当前状态机；
- 短期记忆；
- 动作和声音播放；
- 无网络时使用最近的有效配置。

## 6. 智能体和制作工作室的关系

```text
外观素材 → AvatarVersion
互动视频 → ReactionObservation
习惯问卷 → HabitProfile
声音素材 → SoundAsset
公共动作库 → MotionAsset
行为确认 → BehaviorMotionMapping
```

智能体将这些资源组合为：

```text
PetAgentVersion
├─ 个体档案版本
├─ 数字形象版本
├─ 行为规则版本
├─ 动作映射版本
└─ 运行配置版本
```

模型修改不会自动改变智能体行为，行为修改也不会覆盖模型。发布时选择彼此兼容的一组版本。

## 7. 智能体和大模型的边界

### P0：规则智能体

- 固定事件枚举；
- 状态机；
- 每只宠物独立规则和概率；
- 公共动作库；
- 短期记忆和冷却；
- 本地离线运行。

这已经能形成“每只宠物都有自己的智能体”的产品体验。

### P1：大模型辅助配置

- 根据素材生成候选行为规则；
- 将主人自然语言描述转换成结构化设置；
- 解释为什么选择某个动作；
- 生成多个可选反应方案。

### P2：有限自然语言互动

- 理解未预设但安全的主人表达；
- 把语言意图转换成有限的宠物行为意图；
- 继续由规则层产生最终 `ActionPlan`；
- 不生成超出动作库和设备能力的动作。

## 8. 商户后台保留的智能体功能

- 查看智能体版本和发布记录；
- 查看配置校验错误；
- 停用有问题的动作或声音；
- 修复动作映射；
- 回退到上一版本；
- 处理设备动作兼容问题；
- 审计长期记忆和用户数据访问；
- 管理公共行为模板。

后台不替用户决定宠物的个体性格。涉及个体反应的修改需要回到用户端确认。

## 9. 推荐的整体模块边界

```text
01 用户端 App
   ├─ 宠物档案
   ├─ 数字宠物工作室
   ├─ 宠物智能体
   ├─ 互动预览
   ├─ 设备与商城
   └─ 账号与隐私

02 自动化制作服务
   ├─ 素材检查
   ├─ 3D 生成
   ├─ 自动绑骨
   ├─ 动作重定向
   └─ 质量检查

03 智能体服务
   ├─ 事件规范化
   ├─ 个体档案
   ├─ 状态与短期记忆
   ├─ 行为决策
   ├─ 动作规划
   └─ 配置发布

04 PetBox Runtime
   ├─ 本地感知
   ├─ 本地状态机
   ├─ Animator
   ├─ 声音
   └─ 投影输出

05 商户后台
   ├─ 自动化异常
   ├─ 动作资产与授权
   ├─ 智能体配置诊断
   ├─ 设备
   ├─ 订单
   └─ 售后
```

## 10. 当前先固定的结构

1. **触发事件表**：首版支持哪些人和设备事件。
2. **宠物反应表**：历史素材允许识别哪些有限反应。
3. **动作目录表**：哪些动作已经授权并兼容标准骨架。
4. **状态和优先级**：睡眠、指令和自主行为冲突时如何决定。
5. **设置权限**：主人可以修改什么，系统自动决定什么，后台只能修复什么。

首版建议固定为：

- 6 类输入事件；
- 13 个宠物反应标签；
- 15 至 25 个公共动作；
- 8 至 10 个运行状态；
- 每只宠物 5 至 10 条核心行为规则。

## 11. P0 验收剧本

1. 用户完成一只宠物的素材和问卷。
2. 数字宠物工作室生成模型、动作和已确认反应。
3. App 自动创建该宠物的 `PetAgent` 草稿。
4. 用户设置呼名、一个指令、靠近和睡眠行为。
5. 用户通过模拟器测试连续事件和冲突情况。
6. 系统生成结构化 `ActionPlan` 并驱动 3D 模型。
7. 用户发布 `PetAgentVersion`。
8. PetBox 同步配置并在断网状态下完成基础互动。
9. 用户修改一条行为并发布新版本。
10. 设备更新失败时继续使用上一版本。
