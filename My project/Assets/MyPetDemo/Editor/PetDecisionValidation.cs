using System;
using System.Reflection;
using UnityEngine;
using E = MyPetDemo.PetExperienceDemo.InteractionEvent;

namespace MyPetDemo.Editor
{
    public static class PetDecisionValidation
    {
        private static int checks;
        private static void Check(bool condition, string name)
        { if (!condition) throw new Exception("Decision validation failed: " + name); checks++; }
        private static void Tick(PetDecisionCoordinator c)
        { typeof(PetDecisionCoordinator).GetMethod("Update", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(c, null); }
        public static void Run()
        {
            var profile = new PetRuntimeProfile();
            profile.Validate();
            for (int hour = 0; hour < 24; hour++) Check(profile.At(hour).Contains(hour), "24-hour coverage " + hour);
            Check(profile.At(6).activity > profile.At(12).activity, "dawn activity");
            Check(profile.At(18).activity > profile.At(1).activity, "dusk activity");
            profile.day[0].endHour = 23; profile.day[2].endHour = 1; profile.Validate();
            for (int i = 1; i < profile.day.Length; i++)
                Check(profile.day[i].startHour == profile.day[i-1].endHour && profile.day[i].endHour > profile.day[i].startHour, "valid edited boundaries");
            Check(PetDecisionCoordinator.Priority(E.OpenPalm) == 0, "stop priority");
            Check(PetDecisionCoordinator.Priority(E.Run) < PetDecisionCoordinator.Priority(E.ShortTouch), "command before touch");
            var root = new GameObject("DecisionValidation");
            try {
                var emotion = root.AddComponent<PetEmotionModel>();
                var experience = root.AddComponent<PetExperienceDemo>();
                experience.emotion = emotion;
                var c = root.AddComponent<PetDecisionCoordinator>();
                // Edit-mode AddComponent does not invoke Awake.
                typeof(PetDecisionCoordinator).GetMethod("Awake", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(c, null);
                experience.coordinator = c;
                Check(!c.Submit(E.Run, "test", .1f), "low confidence rejected");
                Check(c.Submit(E.CallName, "test", id: "unique"), "first id");
                Check(!c.Submit(E.CallName, "test", id: "unique"), "duplicate id rejected");
                c.Submit(E.ShortTouch, "test"); c.Submit(E.OpenPalm, "test");
                Check(c.PendingCount == 0 && c.CurrentPriority == 0, "stop clears queue");
                c.Submit(E.ShortTouch, "test"); Tick(c);
                Check(c.PendingCount == 1, "stop hold cannot be overwritten by touch");
                c.ResetDecision(); c.Submit(E.ShortTouch, "test"); c.Submit(E.Run, "test"); Tick(c);
                Check(c.CurrentPriority == 1 && c.PendingCount == 0, "new command supersedes stale touch");
                c.ResetDecision(); c.Submit(E.Approach, "test"); c.Submit(E.Leave, "test");
                Check(c.PendingCount == 1, "latest equal-priority presence event replaces older one");
                c.Submit(E.OpenPalm, "test");
                experience.ExecuteInteraction(E.Sleep, "test");
                Check(experience.HasPendingSequence, "sleep has transition plan");
                c.Submit(E.OpenPalm, "test");
                Check(!experience.HasPendingSequence, "stop cancels delayed sequence");
                experience.ObservePresence(false);
                Check(!experience.PersonPresent && !emotion.PersonPresent, "presence synchronized");
                experience.ObservePresence(true);
                Check(emotion.PersonPresent, "return synchronized");
            } finally { UnityEngine.Object.DestroyImmediate(root); }
            Debug.Log("MYPET_DECISION_VALIDATION_PASSED checks=" + checks);
        }

        [UnityEditor.MenuItem("MyPet/Build Feedback Demo (validated)")]
        public static void BuildFeedbackDemo()
        {
            Run();
            string output = System.IO.Path.GetFullPath(System.IO.Path.Combine(Application.dataPath,
                "../../artifacts/demo/MyPetFeedbackDemo.exe"));
            var result = UnityEditor.BuildPipeline.BuildPlayer(new[] { "Assets/MyPetDemo/Pet14Demo.unity" },
                output, UnityEditor.BuildTarget.StandaloneWindows64, UnityEditor.BuildOptions.None);
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Feedback demo build failed: " + result.summary.result);
            Debug.Log("MYPET_FEEDBACK_BUILD_PASSED " + output);
        }
    }
}
