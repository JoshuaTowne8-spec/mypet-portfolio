# MyPet 小程序界面跳转关系

## 1. 一级导航

小程序只保留两个一级页面：

```mermaid
flowchart LR
    HOME[首页 #/home] <--> ME[My Pet #/me]
```

小程序打开后直接进入首页，不设置启动介绍和登录页面。

## 2. 首页产品选择

首页只展示产品介绍和当前项目入口，不在首页展开制作、互动与设备功能。

```mermaid
flowchart TD
    HOME[首页] --> DIGITAL[数字互动形象详情]
    HOME --> COMPLETE[完整陪伴服务详情]
    DIGITAL --> PROFILE[宠物资料]
    COMPLETE --> PROFILE
```

## 3. 数字互动形象流程

每个阶段使用独立界面，并按顺序进入下一页：

```mermaid
flowchart LR
    PROFILE[1 宠物资料]
    STUDIO[2 数字宠物工作室主轴]
    MATERIALS[2.1 素材体检与档案]
    APPEARANCE_SOUND[外观与声音：照片/叫声]
    POSTURES[日常姿态：站/趴/睡/走/跑/跳 + Extra Poses]
    INTERACTION_MEDIA[互动素材：呼名/指令/靠近]
    HABIT_QUESTIONNAIRE[生活习惯问卷：动作频率与作息]
    PREVIEW[4 整体预览与发布]
    AGENT[5 智能体设置]
    INTERACT[6 互动测试]
    HOME[返回首页]

    PROFILE --> STUDIO
    STUDIO --> MATERIALS
    MATERIALS --> APPEARANCE_SOUND --> POSTURES --> INTERACTION_MEDIA --> HABIT_QUESTIONNAIRE --> STUDIO
    STUDIO --> PREVIEW --> AGENT --> INTERACT --> HOME
```

数字宠物工作室是数字形象制作的主轴；素材体检与档案、外观、模型、绑骨、动作和预览等页面都作为工作室的二级任务页。

## 4. 完整陪伴服务流程

完整服务先完成数字形象，再继续进入 PetBox 流程：

```mermaid
flowchart LR
    INTERACT[完成互动测试]
    SHOP[7 选择 PetBox]
    DETAIL[8 选择配置]
    BIND[9 扫码绑定]
    NETWORK[10 配置 Wi-Fi]
    SYNC[11 同步数字宠物]
    CONTROL[12 设备控制]

    INTERACT --> SHOP --> DETAIL --> BIND --> NETWORK --> SYNC --> CONTROL
```

## 5. My Pet

```mermaid
flowchart TD
    ME[My Pet] --> REGULAR[常规互动模式]
    ME --> PREVIEW[动作预览模式]
    ME --> GUIDE[互动说明弹窗]
    ME --> DEVICE[PetBox 连接弹窗]
```
