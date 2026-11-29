using System;
using System.IO;
using UnityEngine;

namespace MyPetDemo
{
    [Serializable]
    public sealed class CatTimeBlock
    {
        public string label;
        public int startHour;
        public int endHour;
        public float activity;
        public float sleepBias;
        public CatTimeBlock(string name, int start, int end, float active, float sleep)
        { label = name; startHour = start; endHour = end; activity = active; sleepBias = sleep; }
        public bool Contains(float hour) => startHour < endHour
            ? hour >= startHour && hour < endHour : hour >= startHour || hour < endHour;
    }

    [Serializable]
    public sealed class PetRuntimeProfile
    {
        public float friendliness = .72f, playfulness = .56f, calmness = .72f;
        public float sensitivity = .42f, independence = .48f;
        public float doubleTouchSeconds = .55f, longTouchSeconds = .75f;
        public float idleSeconds = 18f, minimumConfidence = .55f;
        public CatTimeBlock[] day = {
            new CatTimeBlock("夜间安静／分段睡眠", 0, 5, .12f, .9f),
            new CatTimeBlock("清晨探索", 5, 8, .85f, .15f),
            new CatTimeBlock("上午整理与休息", 8, 11, .35f, .6f),
            new CatTimeBlock("午间长休息", 11, 15, .15f, .9f),
            new CatTimeBlock("午后轻度观察", 15, 17, .4f, .55f),
            new CatTimeBlock("黄昏活跃互动", 17, 21, .9f, .12f),
            new CatTimeBlock("晚间陪伴与放松", 21, 24, .3f, .65f)
        };
        public void Validate()
        {
            friendliness = Mathf.Clamp01(friendliness); playfulness = Mathf.Clamp01(playfulness);
            calmness = Mathf.Clamp01(calmness); sensitivity = Mathf.Clamp01(sensitivity);
            independence = Mathf.Clamp01(independence);
            doubleTouchSeconds = Mathf.Clamp(doubleTouchSeconds, .2f, .7f);
            longTouchSeconds = Mathf.Clamp(longTouchSeconds, .75f, 2f);
            idleSeconds = Mathf.Clamp(idleSeconds, 8f, 120f);
            minimumConfidence = Mathf.Clamp(minimumConfidence, .1f, .95f);
            // Contiguous boundaries keep the complete day covered without overlaps.
            if (day == null || day.Length != 7) day = new PetRuntimeProfile().day;
            for (int i = 0; i < day.Length; i++)
                if (day[i] == null) day[i] = new PetRuntimeProfile().day[i];
            day[0].startHour = 0;
            for (int i = 0; i < day.Length; i++)
            {
                day[i].endHour = i == 6 ? 24 : Mathf.Clamp(day[i].endHour, day[i].startHour + 1, 18 + i);
                if (i < 6) day[i + 1].startHour = day[i].endHour;
                day[i].activity = Mathf.Clamp01(day[i].activity);
                day[i].sleepBias = Mathf.Clamp01(day[i].sleepBias);
            }
        }
        public CatTimeBlock At(float hour)
        {
            foreach (var block in day) if (block.Contains(Mathf.Repeat(hour, 24f))) return block;
            return day[0];
        }
        public static string SavePath => Path.Combine(Application.persistentDataPath, "cat-runtime-profile.json");
        public static PetRuntimeProfile Load()
        {
            try {
                var profile = File.Exists(SavePath) ? JsonUtility.FromJson<PetRuntimeProfile>(File.ReadAllText(SavePath)) : new PetRuntimeProfile();
                if (profile == null) profile = new PetRuntimeProfile();
                profile.Validate(); return profile;
            } catch (Exception e) { Debug.LogWarning("猫咪配置读取失败，使用默认值：" + e.Message); return new PetRuntimeProfile(); }
        }
        public void Save() { Validate(); File.WriteAllText(SavePath, JsonUtility.ToJson(this, true)); }
    }
}
