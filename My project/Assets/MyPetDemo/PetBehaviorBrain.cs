using System;
using System.Collections.Generic;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Multimodal fusion + a small finite state machine. The animation layer does not
    /// know whether an event came from real hardware, MediaPipe, UDP, or simulation.
    /// </summary>
    public sealed class PetBehaviorBrain : MonoBehaviour
    {
        public enum BehaviorState
        {
            Sleeping,
            Resting,
            Idle,
            Alert,
            Listening,
            Orienting,
            Greeting,
            Engaged,
            Eating,
            Drinking
        }

        public PetSensorHub sensors;
        public Pet14DemoController pet;
        public bool fsmEnabled = true;
        public bool simulatedSensorStory;
        public bool showDebugPanel = true;
        [Range(0f, 1f)] public float presenceConfidence;
        [Range(0f, 1f)] public float interactionConfidence;
        public BehaviorState state = BehaviorState.Idle;
        public int quietHourStart = 23;
        public int quietHourEnd = 7;

        private int seenNameSerial;
        private int seenTouchSerial;
        private bool hadFace;
        private bool hadNearPerson;
        private float lastPresenceAt;
        private float nextDecisionAt;
        private float nextOrientationAt;
        private float storyAt;
        private int storyStep;
        private Vector2 sensorScroll;
        private GUIStyle titleStyle;
        private GUIStyle sectionStyle;
        private GUIStyle smallStyle;
        private readonly Queue<string> eventLog = new Queue<string>();
        private string decision = "等待传感器输入";

        public string CurrentDecision => decision;

        private void Start()
        {
            foreach (string argument in Environment.GetCommandLineArgs())
                if (argument == "--sensor-demo") simulatedSensorStory = true;
            if (pet != null)
            {
                pet.externalBehaviorControllerActive = true;
                pet.automaticMode = false;
            }
            lastPresenceAt = Time.time;
            nextDecisionAt = Time.time + 4f;
            storyAt = Time.time + .5f;
            Log("FSM 已启动，当前使用模拟/UDP 双入口");
        }

        private void Update()
        {
            if (sensors == null || pet == null) return;
            UpdateFusion();
            if (simulatedSensorStory) UpdateSensorStory();
            if (!fsmEnabled) return;

            if (sensors.NameEventSerial != seenNameSerial)
            {
                seenNameSerial = sensors.NameEventSerial;
                Transition(BehaviorState.Listening, 6, "听到名字：先集中注意，再看向主人", 3.5f);
                pet.attention = 1f;
                return;
            }
            if (sensors.TouchEventSerial != seenTouchSerial)
            {
                seenTouchSerial = sensors.TouchEventSerial;
                int motion = sensors.touchZone == "tail" || sensors.touchZone == "paw" ? 12 : 14;
                Transition(BehaviorState.Engaged, motion,
                    "触摸反馈：" + sensors.touchZone + " / " + Mathf.RoundToInt(sensors.touchStrength * 100f) + "%", 4f);
                pet.excitement = Mathf.Clamp01(pet.excitement + .08f);
                return;
            }

            bool face = sensors.FaceFresh && sensors.faceConfidence > .35f;
            bool near = sensors.TofFresh && sensors.tofDistanceMeters < 1.45f;
            if ((face && !hadFace) || (near && !hadNearPerson))
            {
                bool returning = Time.time - lastPresenceAt > 10f;
                Transition(returning ? BehaviorState.Greeting : BehaviorState.Alert,
                    returning ? 9 : 15,
                    returning ? "视觉与距离共同确认主人回来" : "检测到有人靠近", 5f);
                pet.attention = .95f;
                pet.excitement = Mathf.Clamp01(pet.excitement + (returning ? .35f : .12f));
            }
            hadFace = face;
            hadNearPerson = near;

            if (face && Mathf.Abs(sensors.faceX) > .28f && Time.time >= nextOrientationAt)
            {
                nextOrientationAt = Time.time + 3.2f;
                int turn = sensors.faceX < 0f ? 19 : 20;
                Transition(BehaviorState.Orienting, turn,
                    sensors.faceX < 0f ? "注视目标在左侧，身体向左调整" : "注视目标在右侧，身体向右调整", 3f);
            }
            else if (sensors.MicrophoneFresh && sensors.microphoneLevel > .72f && Time.time >= nextDecisionAt)
            {
                Transition(BehaviorState.Alert, 7, "检测到明显声音，转向声音方向", 4f);
                pet.attention = Mathf.Clamp01(pet.attention + .28f);
            }
            else if (Time.time >= nextDecisionAt)
            {
                RunScheduledDecision();
            }
        }

        private void UpdateFusion()
        {
            float tof = sensors.TofFresh ? Mathf.InverseLerp(2.8f, .25f, sensors.tofDistanceMeters) : 0f;
            float face = sensors.FaceFresh ? sensors.faceConfidence : 0f;
            float voice = sensors.MicrophoneFresh ? sensors.microphoneLevel : 0f;
            float touch = sensors.TouchFresh ? sensors.touchStrength : 0f;
            float targetPresence = Mathf.Clamp01(tof * .42f + face * .46f + voice * .12f);
            float targetInteraction = Mathf.Clamp01(face * .28f + voice * .27f + touch * .45f);
            presenceConfidence = Mathf.MoveTowards(presenceConfidence, targetPresence, Time.deltaTime * 1.8f);
            interactionConfidence = Mathf.MoveTowards(interactionConfidence, targetInteraction, Time.deltaTime * 2.4f);
            if (targetPresence > .28f || touch > .2f) lastPresenceAt = Time.time;
        }

        private void RunScheduledDecision()
        {
            bool quietHours = IsQuietHours(DateTime.Now.Hour);
            float absentFor = Time.time - lastPresenceAt;
            if ((quietHours || pet.energy < .14f) && presenceConfidence < .35f)
            {
                Transition(BehaviorState.Sleeping, 2, quietHours ? "作息时间：进入睡眠" : "精力不足：进入睡眠", 10f);
                pet.energy = Mathf.Min(pet.energy + .025f, .4f);
            }
            else if (absentFor > 18f && pet.energy < .42f)
            {
                Transition(BehaviorState.Resting, 10, "长时间无互动，安静陪伴/休息", 9f);
            }
            else if (presenceConfidence > .62f)
            {
                Transition(BehaviorState.Idle, sensors.FaceFresh ? 7 : 15,
                    sensors.FaceFresh ? "保持对主人的视觉注意" : "主人在附近，保持警觉待机", 6f);
            }
            else
            {
                int[] idle = { 0, 0, 0, 15, 7, 12, 14 };
                Transition(BehaviorState.Idle, idle[UnityEngine.Random.Range(0, idle.Length)], "低刺激环境中的自然待机", 7f);
            }
        }

        private bool IsQuietHours(int hour)
        {
            return quietHourStart < quietHourEnd
                ? hour >= quietHourStart && hour < quietHourEnd
                : hour >= quietHourStart || hour < quietHourEnd;
        }

        private void Transition(BehaviorState next, int motion, string reason, float cooldown)
        {
            state = next;
            decision = reason;
            nextDecisionAt = Time.time + cooldown;
            pet.SetExternalBehaviorMessage(next + " · " + reason);
            pet.Play(motion, false);
            Log(next + " — " + reason);
        }

        private void Log(string message)
        {
            eventLog.Enqueue(DateTime.Now.ToString("HH:mm:ss") + "  " + message);
            while (eventLog.Count > 5) eventLog.Dequeue();
        }

        private void UpdateSensorStory()
        {
            if (Time.time < storyAt) return;
            storyAt = Time.time + 4.5f;
            switch (storyStep++ % 6)
            {
                case 0:
                    sensors.SubmitToF(.85f, "auto demo");
                    sensors.SubmitFaceTarget(true, 0f, -.05f, .95f, "auto demo");
                    break;
                case 1:
                    sensors.SubmitMicrophone(.78f, true, .96f, "auto demo");
                    break;
                case 2:
                    sensors.SubmitFaceTarget(true, -.65f, 0f, .95f, "auto demo");
                    break;
                case 3:
                    sensors.SubmitTouch("head", .9f, "auto demo");
                    break;
                case 4:
                    sensors.SubmitFaceTarget(true, .62f, .08f, .9f, "auto demo");
                    break;
                default:
                    sensors.ClearPresence("auto demo");
                    break;
            }
        }

        private void OnGUI()
        {
            if (!showDebugPanel || sensors == null || pet == null) return;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 18, fontStyle = FontStyle.Bold };
                sectionStyle = new GUIStyle(GUI.skin.label) { fontSize = 14, fontStyle = FontStyle.Bold };
                smallStyle = new GUIStyle(GUI.skin.label) { fontSize = 12, wordWrap = true };
            }

            float width = Mathf.Min(380f, Screen.width * .38f);
            GUILayout.BeginArea(new Rect(Screen.width - width - 16, 16, width, Screen.height - 32), GUI.skin.box);
            sensorScroll = GUILayout.BeginScrollView(sensorScroll);
            GUILayout.Label("Perception · Hardware Bridge", titleStyle);
            GUILayout.Label("FSM: " + state + "   决策：" + decision, smallStyle);
            GUILayout.Label("来源：" + sensors.LastPacketSource + "   UDP包：" + sensors.PacketCount, smallStyle);

            GUILayout.Label("多模态融合", sectionStyle);
            GUILayout.Label("存在置信度  " + Mathf.RoundToInt(presenceConfidence * 100f) + "%");
            GUILayout.HorizontalSlider(presenceConfidence, 0f, 1f);
            GUILayout.Label("互动置信度  " + Mathf.RoundToInt(interactionConfidence * 100f) + "%");
            GUILayout.HorizontalSlider(interactionConfidence, 0f, 1f);

            GUILayout.Label("传感器", sectionStyle);
            GUILayout.Label("ToF：" + (sensors.TofFresh ? sensors.tofDistanceMeters.ToString("0.00") + " m" : "等待数据") +
                            "   麦克风：" + Mathf.RoundToInt(sensors.microphoneLevel * 100f) + "%", smallStyle);
            GUILayout.Label("触摸：" + sensors.touchZone + "   摄像头人脸：" +
                            (sensors.FaceFresh ? "已检测" : "未检测"), smallStyle);
            if (sensors.FaceFresh)
                GUILayout.Label("注视目标 x=" + sensors.faceX.ToString("0.00") + " y=" + sensors.faceY.ToString("0.00") +
                                " 置信度=" + Mathf.RoundToInt(sensors.faceConfidence * 100f) + "%", smallStyle);

            GUILayout.BeginHorizontal();
            if (GUILayout.Button("主人靠近"))
            {
                sensors.SubmitToF(.75f);
                sensors.SubmitFaceTarget(true, 0f, 0f, .96f);
            }
            if (GUILayout.Button("主人离开")) sensors.ClearPresence();
            if (GUILayout.Button("呼叫名字")) sensors.SubmitMicrophone(.82f, true, .98f);
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("触摸头部")) sensors.SubmitTouch("head", .92f);
            if (GUILayout.Button("触摸尾巴")) sensors.SubmitTouch("tail", .82f);
            if (GUILayout.Button("突然声音")) sensors.SubmitMicrophone(.9f);
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("目标在左")) sensors.SubmitFaceTarget(true, -.7f, 0f, .95f);
            if (GUILayout.Button("目标居中")) sensors.SubmitFaceTarget(true, 0f, 0f, .95f);
            if (GUILayout.Button("目标在右")) sensors.SubmitFaceTarget(true, .7f, 0f, .95f);
            GUILayout.EndHorizontal();

            GUILayout.Space(6);
            if (GUILayout.Button(simulatedSensorStory ? "■ 停止自动传感器演示" : "▶ 运行自动传感器演示", GUILayout.Height(30)))
            {
                simulatedSensorStory = !simulatedSensorStory;
                storyAt = Time.time;
                storyStep = 0;
            }
            GUILayout.BeginHorizontal();
            if (GUILayout.Button(fsmEnabled ? "FSM：开启" : "FSM：关闭")) fsmEnabled = !fsmEnabled;
            if (GUILayout.Button(sensors.UdpRunning ? "UDP：监听中" : "UDP：已关闭"))
                sensors.SetUdpEnabled(!sensors.UdpRunning);
            GUILayout.EndHorizontal();

            GUILayout.Label("事件记录", sectionStyle);
            foreach (string line in eventLog) GUILayout.Label(line, smallStyle);
            GUILayout.EndScrollView();
            GUILayout.EndArea();

            if (sensors.FaceFresh)
            {
                float x = Screen.width * .5f + sensors.faceX * Screen.width * .18f;
                float y = Screen.height * .48f - sensors.faceY * Screen.height * .18f;
                GUI.Box(new Rect(x - 34f, y - 14f, 68f, 28f), "注视目标");
            }
        }
    }
}
