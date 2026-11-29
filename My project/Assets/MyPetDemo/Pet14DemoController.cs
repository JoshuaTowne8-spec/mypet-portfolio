using System;
using UnityEngine;

namespace MyPetDemo
{
    public sealed class Pet14DemoController : MonoBehaviour
    {
        public event Action<int, Motion> MotionPlayed;

        [Serializable]
        public sealed class Motion
        {
            public string label;
            public string category;
            public string variant;
            public string stateName;
            public bool loop;
            public bool returnToStand;
            public AnimationClip clip;
        }

        public Animator animator;
        public Motion[] motions;
        public string petName = "皮蛋";
        public bool automaticMode = true;
        public bool externalBehaviorControllerActive;
        public bool showLegacyPanel = true;
        public bool acceptLegacyShortcuts = true;
        [Range(0f, 1f)] public float energy = .72f;
        [Range(0f, 1f)] public float excitement = .34f;
        [Range(0f, 1f)] public float attention = .42f;

        private int current;
        private float returnAt = -1f;
        private float nextAutomaticAt;
        private Vector2 scroll;
        private GUIStyle titleStyle;
        private GUIStyle sectionStyle;
        private GUIStyle labelStyle;
        private string capturePath;
        private float captureAt;
        private string behaviorMessage = "平静地观察周围";

        private void Start()
        {
            Play(0, false);
            nextAutomaticAt = Time.time + UnityEngine.Random.Range(6f, 9f);
            var arguments = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < arguments.Length; i++)
                if (arguments[i] == "--capture-demo")
                {
                    capturePath = arguments[i + 1];
                    captureAt = Time.time + 2f;
                    break;
                }
        }

        private void Update()
        {
            energy = Mathf.Clamp01(energy - Time.deltaTime * .0012f);
            excitement = Mathf.MoveTowards(excitement, .28f, Time.deltaTime * .012f);
            attention = Mathf.MoveTowards(attention, .38f, Time.deltaTime * .016f);

            if (captureAt > 0f && Time.time >= captureAt)
            {
                ScreenCapture.CaptureScreenshot(capturePath);
                captureAt = -1f;
            }
            if (returnAt > 0f && Time.time >= returnAt)
            {
                returnAt = -1f;
                Play(energy < .22f ? 14 : 0, false);
            }
            if (!externalBehaviorControllerActive && automaticMode && returnAt < 0f && Time.time >= nextAutomaticAt)
                RunAutomaticBehavior();

            if (acceptLegacyShortcuts)
            {
                if (Input.GetKeyDown(KeyCode.Space)) Play(0);
                if (Input.GetKeyDown(KeyCode.A)) automaticMode = !automaticMode;
                if (Input.GetKeyDown(KeyCode.N)) TriggerEvent(0);
                if (Input.GetKeyDown(KeyCode.H)) TriggerEvent(2);
            }
        }

        public void Play(int index, bool userInitiated = true)
        {
            if (motions == null || index < 0 || index >= motions.Length || animator == null) return;
            var motion = motions[index];
            if (motion.clip == null) return;
            current = index;
            animator.CrossFadeInFixedTime(motion.stateName, .28f, 0, 0f);
            MotionPlayed?.Invoke(index, motion);
            returnAt = motion.returnToStand
                ? Time.time + Mathf.Max(1f, motion.clip.length - .22f)
                : -1f;
            if (userInitiated)
            {
                attention = Mathf.Clamp01(attention + .12f);
                behaviorMessage = "正在执行：" + motion.label;
            }
            float wait = motion.loop
                ? UnityEngine.Random.Range(7f, 13f)
                : Mathf.Max(3f, motion.clip.length + UnityEngine.Random.Range(2f, 5f));
            nextAutomaticAt = Time.time + wait;
        }

        public void SetExternalBehaviorMessage(string message)
        {
            behaviorMessage = message;
        }

        public int CurrentMotionIndex => current;
        public string CurrentMotionLabel => motions != null && current >= 0 && current < motions.Length
            ? motions[current].label
            : "None";

        private void RunAutomaticBehavior()
        {
            int choice;
            if (energy < .16f)
            {
                choice = 2;
                behaviorMessage = "精力较低，主动进入睡眠";
            }
            else if (excitement > .72f)
            {
                int[] excited = { 4, 5, 9, 17 };
                choice = excited[UnityEngine.Random.Range(0, excited.Length)];
                behaviorMessage = "兴奋状态下主动活动";
            }
            else if (attention > .68f)
            {
                int[] attentive = { 7, 12, 15, 19, 20 };
                choice = attentive[UnityEngine.Random.Range(0, attentive.Length)];
                behaviorMessage = "注意到环境变化，正在查看";
            }
            else
            {
                int roll = UnityEngine.Random.Range(0, 24);
                if (roll < 14) choice = 0;
                else if (roll < 17) choice = 14;
                else if (roll < 21) choice = 7;
                else if (roll == 23) choice = 13;
                else choice = UnityEngine.Random.value < .5f ? 19 : 20;
                behaviorMessage = "自主待机行为";
            }
            Play(choice, false);
        }

        private void TriggerEvent(int eventIndex)
        {
            switch (eventIndex)
            {
                case 0:
                    attention = 1f;
                    behaviorMessage = "听到名字，注意力集中";
                    Play(6, false);
                    break;
                case 1:
                    attention = .92f;
                    excitement = Mathf.Clamp01(excitement + .22f);
                    behaviorMessage = "发现主人靠近，准备倾听";
                    Play(8, false);
                    break;
                case 2:
                    energy = Mathf.Max(energy, .75f);
                    excitement = 1f;
                    attention = 1f;
                    behaviorMessage = "主人回家，主动欢迎";
                    Play(9, false);
                    break;
                case 3:
                    excitement = .12f;
                    attention = .32f;
                    behaviorMessage = "进入安静陪伴状态";
                    Play(10, false);
                    break;
                case 4:
                    energy = .08f;
                    excitement = .08f;
                    behaviorMessage = "作息触发，准备入睡";
                    Play(11, false);
                    break;
                case 5:
                    energy = Mathf.Clamp01(energy + .12f);
                    attention = .82f;
                    behaviorMessage = "检测到食物";
                    Play(21, false);
                    break;
                case 6:
                    attention = .68f;
                    behaviorMessage = "饮水行为";
                    Play(22, false);
                    break;
                case 7:
                    energy = .82f;
                    excitement = .3f;
                    behaviorMessage = "从睡眠中醒来";
                    Play(23, false);
                    break;
            }
        }

        private void DrawMeter(string name, ref float value)
        {
            GUILayout.BeginHorizontal();
            GUILayout.Label(name, GUILayout.Width(58));
            value = GUILayout.HorizontalSlider(value, 0f, 1f, GUILayout.Width(190));
            GUILayout.Label(Mathf.RoundToInt(value * 100f) + "%", GUILayout.Width(40));
            GUILayout.EndHorizontal();
        }

        private void OnGUI()
        {
            if (!showLegacyPanel || motions == null) return;
            if (titleStyle == null)
            {
                titleStyle = new GUIStyle(GUI.skin.label) { fontSize = 20, fontStyle = FontStyle.Bold };
                sectionStyle = new GUIStyle(GUI.skin.label) { fontSize = 16, fontStyle = FontStyle.Bold };
                labelStyle = new GUIStyle(GUI.skin.label) { fontSize = 13, wordWrap = true };
            }
            float width = Mathf.Min(390f, Screen.width * .42f);
            GUILayout.BeginArea(new Rect(16, 16, width, Screen.height - 32), GUI.skin.box);
            GUILayout.Label(petName + " · Living Behavior Demo", titleStyle);
            GUILayout.Label("拖动旋转，滚轮缩放；空格复位，A切换自主模式。", labelStyle);
            GUILayout.Label("状态：" + behaviorMessage, labelStyle);

            GUILayout.BeginHorizontal();
            if (GUILayout.Button(externalBehaviorControllerActive ? "● 传感器 FSM 接管" :
                    (automaticMode ? "● 自主行为：开启" : "○ 自主行为：关闭"), GUILayout.Height(30)))
            {
                if (!externalBehaviorControllerActive)
                {
                    automaticMode = !automaticMode;
                    nextAutomaticAt = Time.time + 3f;
                }
            }
            if (GUILayout.Button(externalBehaviorControllerActive ? "由右侧传感器驱动" : "立即随机反应", GUILayout.Height(30)) &&
                !externalBehaviorControllerActive) RunAutomaticBehavior();
            GUILayout.EndHorizontal();

            DrawMeter("精力", ref energy);
            DrawMeter("兴奋", ref excitement);
            DrawMeter("注意", ref attention);

            GUILayout.Label("环境事件", sectionStyle);
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("呼叫名字")) TriggerEvent(0);
            if (GUILayout.Button("主人靠近")) TriggerEvent(1);
            if (GUILayout.Button("欢迎回家")) TriggerEvent(2);
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("安静陪伴")) TriggerEvent(3);
            if (GUILayout.Button("到睡觉时间")) TriggerEvent(4);
            if (GUILayout.Button("唤醒")) TriggerEvent(7);
            GUILayout.EndHorizontal();
            GUILayout.BeginHorizontal();
            if (GUILayout.Button("提供食物")) TriggerEvent(5);
            if (GUILayout.Button("提供饮水")) TriggerEvent(6);
            GUILayout.EndHorizontal();

            scroll = GUILayout.BeginScrollView(scroll);
            string previous = "";
            for (int i = 0; i < motions.Length; i++)
            {
                var motion = motions[i];
                if (motion.category != previous)
                {
                    GUILayout.Space(8);
                    GUILayout.Label(motion.category, sectionStyle);
                    previous = motion.category;
                }
                var text = (i == current ? "▶ " : "   ") + motion.label + "  ·  " + motion.variant;
                if (GUILayout.Button(text, GUILayout.Height(30))) Play(i);
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }
    }
}
