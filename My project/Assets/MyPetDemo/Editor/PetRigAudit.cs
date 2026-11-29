using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;

namespace MyPetDemo.Editor
{
    public static class PetRigAudit
    {
        private const string ModelPath = "Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx";

        [Serializable]
        private sealed class AuditReport
        {
            public string modelPath;
            public string generatedAt;
            public int transformCount;
            public string[] allTransforms;
            public string[] relevantTransforms;
            public RendererReport[] renderers;
            public string[] conclusions;
        }

        [Serializable]
        private sealed class RendererReport
        {
            public string renderer;
            public string mesh;
            public int vertexCount;
            public int blendShapeCount;
            public string[] blendShapes;
            public int boneCount;
            public BoneReport[] relevantBones;
        }

        [Serializable]
        private sealed class BoneReport
        {
            public int index;
            public string name;
            public int weightedVertices;
            public float totalWeight;
            public float maximumWeight;
        }

        [MenuItem("MyPet/Audit Micro Motion Rig")]
        public static void Run()
        {
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (model == null) throw new FileNotFoundException("Model asset not found", ModelPath);

            var transforms = model.GetComponentsInChildren<Transform>(true);
            var relevantNames = transforms.Select(t => t.name)
                .Where(IsRelevantBoneName)
                .OrderBy(n => n, StringComparer.Ordinal)
                .ToArray();

            var rendererReports = new List<RendererReport>();
            foreach (var renderer in model.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = renderer.sharedMesh;
                if (mesh == null) continue;
                var bones = renderer.bones;
                var counts = new int[bones.Length];
                var totals = new float[bones.Length];
                var maxima = new float[bones.Length];
                var weights = mesh.boneWeights;
                for (int vertex = 0; vertex < weights.Length; vertex++)
                {
                    var w = weights[vertex];
                    AddWeight(w.boneIndex0, w.weight0, counts, totals, maxima);
                    AddWeight(w.boneIndex1, w.weight1, counts, totals, maxima);
                    AddWeight(w.boneIndex2, w.weight2, counts, totals, maxima);
                    AddWeight(w.boneIndex3, w.weight3, counts, totals, maxima);
                }

                var blendShapes = Enumerable.Range(0, mesh.blendShapeCount)
                    .Select(mesh.GetBlendShapeName).ToArray();
                var relevantBones = Enumerable.Range(0, bones.Length)
                    .Where(i => bones[i] != null && IsRelevantBoneName(bones[i].name))
                    .Select(i => new BoneReport {
                        index = i,
                        name = bones[i].name,
                        weightedVertices = counts[i],
                        totalWeight = totals[i],
                        maximumWeight = maxima[i]
                    })
                    .ToArray();

                rendererReports.Add(new RendererReport {
                    renderer = renderer.name,
                    mesh = mesh.name,
                    vertexCount = mesh.vertexCount,
                    blendShapeCount = mesh.blendShapeCount,
                    blendShapes = blendShapes,
                    boneCount = bones.Length,
                    relevantBones = relevantBones
                });
            }

            var report = new AuditReport {
                modelPath = ModelPath,
                generatedAt = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss"),
                transformCount = transforms.Length,
                allTransforms = transforms.Select(t => t.name)
                    .OrderBy(n => n, StringComparer.Ordinal).ToArray(),
                relevantTransforms = relevantNames,
                renderers = rendererReports.ToArray(),
                conclusions = BuildConclusions(rendererReports)
            };

            string outputDir = Path.GetFullPath(Path.Combine(Application.dataPath,
                "../../artifacts/rig_audit"));
            Directory.CreateDirectory(outputDir);
            string output = Path.Combine(outputDir, "micro_motion_rig_audit.json");
            File.WriteAllText(output, JsonUtility.ToJson(report, true));
            Debug.Log("MICRO_MOTION_RIG_AUDIT=" + output);
        }

        private static void AddWeight(int index, float weight, int[] counts, float[] totals, float[] maxima)
        {
            if (weight <= .000001f || index < 0 || index >= counts.Length) return;
            counts[index]++;
            totals[index] += weight;
            maxima[index] = Mathf.Max(maxima[index], weight);
        }

        private static bool IsRelevantBoneName(string name)
        {
            if (string.IsNullOrEmpty(name)) return false;
            string n = name.ToLowerInvariant();
            return n.Contains("eye") || n.Contains("eyelid") || n.Contains("ear") ||
                   n.Contains("jaw") || n.Contains("tongue") || n.Contains("tail") ||
                   n.Contains("neck") || n.Contains("head") || n.Contains("spine") ||
                   n.Contains("chest") || n.Contains("whisker");
        }

        private static string[] BuildConclusions(List<RendererReport> renderers)
        {
            var all = renderers.SelectMany(r => r.relevantBones).ToArray();
            bool HasWeighted(string token) => all.Any(b =>
                b.name.IndexOf(token, StringComparison.OrdinalIgnoreCase) >= 0 && b.weightedVertices > 0);
            bool hasEyeGeometry = renderers.Any(r =>
                r.renderer.IndexOf("eye", StringComparison.OrdinalIgnoreCase) >= 0 ||
                r.mesh.IndexOf("eye", StringComparison.OrdinalIgnoreCase) >= 0);

            return new[] {
                hasEyeGeometry
                    ? "An eye-named renderer or mesh exists; inspect it manually before enabling eye motion."
                    : "No eye-named renderer or mesh was found. Blink and eyeball motion must remain disabled.",
                HasWeighted("Jaw")
                    ? "Jaw bones influence vertices and can support a restrained mouth-opening motion."
                    : "Jaw bones have no effective vertex weights; use head/jaw silhouette acting only.",
                HasWeighted("Tongue")
                    ? "Tongue bones influence vertices and may support licking after visual validation."
                    : "Tongue bones have no effective vertex weights; literal tongue licking is unavailable.",
                HasWeighted("Ear")
                    ? "Ear bones influence vertices and can support independent ear motion."
                    : "Ear bones have no effective vertex weights; ear motion requires repainting weights.",
                HasWeighted("Tail")
                    ? "Tail bones influence vertices and can support layered tail motion."
                    : "Tail bones have no effective vertex weights; tail motion requires repainting weights."
            };
        }
    }
}
