using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace MyPetDemo.Editor
{
    public static class TurnMotionAnalyzer
    {
        private const string ModelPath = "Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx";

        public static void Analyze()
        {
            string output = Path.GetFullPath(Path.Combine(Application.dataPath,
                "../../artifacts/demo/turn_motion_samples.csv"));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (model == null) throw new FileNotFoundException(ModelPath);
            var clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>().ToArray();
            var builder = new StringBuilder();
            builder.AppendLine("clip,n,time,lf_x,lf_y,lf_z,rf_x,rf_y,rf_z,lb_x,lb_y,lb_z,rb_x,rb_y,rb_z");
            Sample(model, clips.First(c => c.name.StartsWith("MyPet_20_", StringComparison.Ordinal)), builder);
            Sample(model, clips.First(c => c.name.StartsWith("MyPet_21_", StringComparison.Ordinal)), builder);
            File.WriteAllText(output, builder.ToString(), Encoding.UTF8);
            Debug.Log("TURN_MOTION_SAMPLES=" + output);
        }

        private static void Sample(GameObject model, AnimationClip clip, StringBuilder builder)
        {
            var instance = UnityEngine.Object.Instantiate(model);
            try
            {
                string[] names = { "RigLFLegAnkle", "RigRFLegAnkle", "RigLBLegAnkle", "RigRBLegAnkle" };
                Transform[] paws = names.Select(n => instance.GetComponentsInChildren<Transform>(true)
                    .FirstOrDefault(t => t.name == n)).ToArray();
                if (paws.Any(p => p == null)) throw new Exception("Turn analyzer could not resolve all paw bones");
                const int samples = 141;
                for (int i = 0; i < samples; i++)
                {
                    float n = i / (samples - 1f);
                    clip.SampleAnimation(instance, n * clip.length);
                    builder.Append(clip.name).Append(',').Append(F(n)).Append(',').Append(F(n * clip.length));
                    foreach (Transform paw in paws)
                    {
                        Vector3 p = instance.transform.InverseTransformPoint(paw.position);
                        builder.Append(',').Append(F(p.x)).Append(',').Append(F(p.y)).Append(',').Append(F(p.z));
                    }
                    builder.AppendLine();
                }
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(instance);
            }
        }

        private static string F(float value)
        {
            return value.ToString("0.######", CultureInfo.InvariantCulture);
        }
    }
}
