using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MyPetDemo.Editor
{
    public static class Pet14DemoBuilder
    {
        private const string Folder = "Assets/MyPetDemo";
        private const string ModelPath = Folder + "/MyPet_Cat_Expanded_Actions.fbx";
        private const string TexturePath = Folder + "/Cat_BaseColor.jpeg";
        private const string MaterialPath = Folder + "/DemoCatTextured.mat";
        private const string PrefabPath = Folder + "/MyPetCatTextured.prefab";
        private const string ControllerPath = Folder + "/Pet14.controller";
        private const string ScenePath = Folder + "/Pet14Demo.unity";
        private const string ManifestPath = Folder + "/expanded_manifest.json";

        [Serializable]
        private sealed class ActionManifest
        {
            public ManifestAction[] actions;
        }

        [Serializable]
        private sealed class ManifestAction
        {
            public int id;
            public string label;
            public string category;
            public string variant;
            public bool loop;
            public bool return_to_stand;
            public string action;
        }

        [MenuItem("MyPet/Build Expanded Pet Demo")]
        public static void Build()
        {
            if (!File.Exists(ModelPath)) throw new FileNotFoundException(ModelPath);
            if (!File.Exists(ManifestPath)) throw new FileNotFoundException(ManifestPath);
            var manifest = JsonUtility.FromJson<ActionManifest>(File.ReadAllText(ManifestPath));
            if (manifest == null || manifest.actions == null || manifest.actions.Length == 0)
                throw new Exception("Expanded action manifest is empty: " + ManifestPath);
            var catalog = manifest.actions.OrderBy(a => a.id).ToArray();
            int motionCount = catalog.Length;
            AssetDatabase.ImportAsset(ModelPath, ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            var importer = AssetImporter.GetAtPath(ModelPath) as ModelImporter;
            if (importer == null) throw new Exception("FBX importer unavailable");
            importer.animationType = ModelImporterAnimationType.Generic;
            importer.importAnimation = true;
            importer.animationCompression = ModelImporterAnimationCompression.Off;
            // The FBX is regenerated as the action catalog grows. Clear any stale,
            // user-defined clip list from the previous export so Unity discovers
            // every take in the new file (24 -> 57 in the current catalog).
            importer.clipAnimations = Array.Empty<ModelImporterClipAnimation>();
            importer.SaveAndReimport();

            var clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath)
                .OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__", StringComparison.OrdinalIgnoreCase))
                .ToArray();
            var matched = new AnimationClip[motionCount];
            for (int i = 0; i < motionCount; i++)
            {
                string expected = catalog[i].action;
                matched[i] = clips.FirstOrDefault(c => c.name.Equals(expected, StringComparison.Ordinal));
                if (matched[i] == null)
                    throw new Exception("Missing clip " + expected + "; imported clips: " +
                                        string.Join(", ", clips.Select(c => c.name)));
            }

            var clipSettings = importer.defaultClipAnimations;
            foreach (var settings in clipSettings)
            {
                for (int i = 0; i < motionCount; i++)
                    if (settings.name.Equals(catalog[i].action, StringComparison.Ordinal))
                        settings.loopTime = catalog[i].loop;
            }
            if (clipSettings.Length > 0)
            {
                importer.clipAnimations = clipSettings;
                importer.SaveAndReimport();
                clips = AssetDatabase.LoadAllAssetsAtPath(ModelPath).OfType<AnimationClip>().ToArray();
                for (int i = 0; i < motionCount; i++)
                    matched[i] = clips.First(c => c.name.Equals(catalog[i].action, StringComparison.Ordinal));
            }

            AssetDatabase.DeleteAsset(ControllerPath);
            var controller = AnimatorController.CreateAnimatorControllerAtPath(ControllerPath);
            var stateMachine = controller.layers[0].stateMachine;
            for (int i = 0; i < motionCount; i++)
            {
                var state = stateMachine.AddState(matched[i].name, new Vector3((i % 4) * 220, (i / 4) * 95, 0));
                state.motion = matched[i];
                state.writeDefaultValues = true;
                if (i == 0) stateMachine.defaultState = state;
            }

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>(ModelPath);
            if (modelAsset == null) throw new Exception("Cat model missing from FBX");
            var cat = PrefabUtility.InstantiatePrefab(modelAsset) as GameObject;
            cat.name = "MyPet Cat";
            cat.transform.position = Vector3.zero;

            AssetDatabase.ImportAsset(TexturePath,
                ImportAssetOptions.ForceSynchronousImport | ImportAssetOptions.ForceUpdate);
            var textureImporter = AssetImporter.GetAtPath(TexturePath) as TextureImporter;
            if (textureImporter == null) throw new Exception("Cat base-color texture importer unavailable");
            textureImporter.textureType = TextureImporterType.Default;
            textureImporter.sRGBTexture = true;
            textureImporter.alphaSource = TextureImporterAlphaSource.None;
            textureImporter.mipmapEnabled = true;
            textureImporter.maxTextureSize = 4096;
            textureImporter.textureCompression = TextureImporterCompression.Uncompressed;
            textureImporter.filterMode = FilterMode.Bilinear;
            textureImporter.wrapMode = TextureWrapMode.Clamp;
            textureImporter.SaveAndReimport();

            var catTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(TexturePath);
            if (catTexture == null) throw new Exception("Cat base-color texture missing: " + TexturePath);
            var catShader = Shader.Find("MyPet/DoubleSidedTexture");
            if (catShader == null) throw new Exception("MyPet double-sided texture shader unavailable");
            AssetDatabase.DeleteAsset(MaterialPath);
            var catMaterial = new Material(catShader);
            catMaterial.name = "MyPet Cat Textured";
            catMaterial.SetTexture("_MainTex", catTexture);
            catMaterial.SetColor("_Color", Color.white);
            AssetDatabase.CreateAsset(catMaterial, MaterialPath);
            foreach (var renderer in cat.GetComponentsInChildren<Renderer>())
            {
                renderer.sharedMaterial = catMaterial;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
            }
            var animator = cat.GetComponent<Animator>();
            if (animator == null) animator = cat.AddComponent<Animator>();
            animator.runtimeAnimatorController = controller;
            animator.applyRootMotion = false;

            AssetDatabase.DeleteAsset(PrefabPath);
            PrefabUtility.SaveAsPrefabAsset(cat, PrefabPath);

            var driver = new GameObject("Action Selection").AddComponent<Pet14DemoController>();
            driver.petName = "皮蛋";
            driver.animator = animator;
            driver.automaticMode = false;
            driver.motions = Enumerable.Range(0, motionCount).Select(i => new Pet14DemoController.Motion {
                label = catalog[i].label, category = catalog[i].category, variant = catalog[i].variant,
                stateName = matched[i].name, loop = catalog[i].loop,
                returnToStand = catalog[i].return_to_stand, clip = matched[i]
            }).ToArray();

            var sensorHub = driver.gameObject.AddComponent<PetSensorHub>();
            sensorHub.listenForUdp = true;
            sensorHub.udpPort = 27842;
            sensorHub.soundThreshold = .35f;
            sensorHub.loudSoundThreshold = .92f;
            sensorHub.soundAttackFrames = 2;
            var behaviorBrain = driver.gameObject.AddComponent<PetBehaviorBrain>();
            behaviorBrain.sensors = sensorHub;
            behaviorBrain.pet = driver;
            behaviorBrain.fsmEnabled = false;
            behaviorBrain.showDebugPanel = false;
            var experience = driver.gameObject.AddComponent<PetExperienceDemo>();
            experience.pet = driver;
            experience.sensors = sensorHub;
            experience.sensorBrain = behaviorBrain;
            experience.enableMouseInput = false;
            experience.showControlPanel = false;
            var emotion = driver.gameObject.AddComponent<PetEmotionModel>();
            var microMotion = driver.gameObject.AddComponent<PetMicroMotionController>();
            microMotion.pet = driver;
            microMotion.animator = animator;
            microMotion.emotion = emotion;
            microMotion.ambientEnabled = false;
            microMotion.breathingEnabled = false;
            microMotion.tailEnabled = false;
            microMotion.automaticCareActions = false;
            microMotion.headScanEnabled = false;
            microMotion.enabled = false;
            experience.emotion = emotion;
            experience.microMotion = microMotion;
            var llmBridge = driver.gameObject.AddComponent<PetLLMActionBridge>();
            llmBridge.experience = experience;
            llmBridge.pet = driver;
            llmBridge.sensors = sensorHub;
            llmBridge.listenForPlans = true;
            llmBridge.actionPort = 27843;
            llmBridge.loopbackOnly = true;
            llmBridge.takeOverAutonomy = false;
            llmBridge.showStatus = false;
            var sensorRouter = driver.gameObject.AddComponent<PetSensorBehaviorRouter>();
            sensorRouter.sensors = sensorHub;
            sensorRouter.experience = experience;
            sensorRouter.llmBridge = llmBridge;
            sensorRouter.localRulesEnabled = true;
            sensorRouter.waitForGatewayPlan = true;

            Bounds bounds = new Bounds(cat.transform.position, Vector3.one * .7f);
            var renderers = cat.GetComponentsInChildren<Renderer>();
            if (renderers.Length > 0)
            {
                bounds = renderers[0].bounds;
                foreach (var renderer in renderers.Skip(1)) bounds.Encapsulate(renderer.bounds);
            }
            float size = Mathf.Max(bounds.size.x, bounds.size.y, bounds.size.z);
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            floor.name = "Floor";
            floor.transform.position = new Vector3(bounds.center.x, bounds.min.y - .005f, bounds.center.z);
            floor.transform.localScale = Vector3.one * Mathf.Max(.3f, size * .45f);
            var floorMaterial = new Material(Shader.Find("Standard"));
            floorMaterial.color = new Color(.22f, .25f, .29f);
            AssetDatabase.DeleteAsset(Folder + "/DemoFloor.mat");
            AssetDatabase.CreateAsset(floorMaterial, Folder + "/DemoFloor.mat");
            floor.GetComponent<Renderer>().sharedMaterial = floorMaterial;
            // Keep the collider for grounding/navigation but hide the demo plane.
            floor.GetComponent<Renderer>().enabled = false;

            var targetMarker = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            targetMarker.name = "User / Navigation Target";
            targetMarker.transform.position = new Vector3(bounds.center.x, bounds.min.y + .008f,
                bounds.center.z + size * 1.05f);
            targetMarker.transform.localScale = new Vector3(size * .13f, .008f, size * .13f);
            UnityEngine.Object.DestroyImmediate(targetMarker.GetComponent<Collider>());
            var targetMaterial = new Material(Shader.Find("Standard"));
            targetMaterial.color = new Color(.22f, .67f, .95f);
            targetMaterial.SetFloat("_Glossiness", .15f);
            AssetDatabase.DeleteAsset(Folder + "/DemoNavigationTarget.mat");
            AssetDatabase.CreateAsset(targetMaterial, Folder + "/DemoNavigationTarget.mat");
            targetMarker.GetComponent<Renderer>().sharedMaterial = targetMaterial;

            var locomotion = driver.gameObject.AddComponent<PetLocomotionController>();
            locomotion.pet = driver;
            locomotion.actorRoot = cat.transform;
            locomotion.userTarget = targetMarker.transform;
            locomotion.groundCollider = floor.GetComponent<Collider>();
            locomotion.arenaCenter = new Vector3(bounds.center.x, cat.transform.position.y, bounds.center.z);
            locomotion.arenaRadius = Mathf.Max(.9f, size * 1.85f);
            locomotion.walkSpeed = Mathf.Clamp(size * .35f, .22f, .48f);
            locomotion.runSpeed = Mathf.Clamp(size * .78f, .48f, .95f);
            locomotion.stoppingDistance = Mathf.Clamp(size * .22f, .14f, .32f);
            locomotion.runToWalkDistance = Mathf.Clamp(size * .72f, .45f, 1.0f);
            locomotion.obstacleProbeRadius = Mathf.Clamp(size * .08f, .05f, .14f);
            locomotion.obstacleProbeDistance = Mathf.Clamp(size * .48f, .28f, .65f);
            locomotion.showTargetMarker = false;
            // The fitted Animalia cat mesh looks along local -X, while Unity navigation
            // conventionally treats local +Z as forward.
            locomotion.visualForwardYawOffsetDegrees = -90f;
            experience.locomotion = locomotion;

            var cameraObject = new GameObject("Demo Camera");
            cameraObject.tag = "MainCamera";
            var camera = cameraObject.AddComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = Color.black;
            // 60 degrees was visually too wide for the projection output. A 37.5
            // degree vertical FOV makes the pet approximately 1.7x larger on
            // screen without changing its rig, movement distances or sensor space.
            camera.fieldOfView = 37.5f;
            var hologramOutput = cameraObject.AddComponent<PetHologramOutput>();
            hologramOutput.outputCamera = camera;
            hologramOutput.targetResolution = new Vector2Int(1280, 720);
            hologramOutput.targetAspect = new Vector2(16f, 9f);
            hologramOutput.safeScale = .88f;
            camera.nearClipPlane = .01f;
            var orbit = cameraObject.AddComponent<PetDemoOrbitCamera>();
            orbit.target = bounds.center;
            orbit.followTarget = null;
            orbit.followHeight = Mathf.Max(.12f, bounds.center.y - cat.transform.position.y);
            orbit.distance = Mathf.Max(.8f, size * 1.35f);
            Vector3 fixedTarget = bounds.center + Vector3.up * size * .03f;
            Vector3 fixedCameraPosition = fixedTarget + Vector3.left * orbit.distance +
                                          Vector3.up * size * .12f;
            cameraObject.transform.SetPositionAndRotation(fixedCameraPosition,
                Quaternion.LookRotation(fixedTarget - fixedCameraPosition, Vector3.up));
            orbit.target = fixedTarget;
            orbit.yaw = 90f;
            orbit.pitch = Mathf.Atan2(size * .12f, orbit.distance) * Mathf.Rad2Deg;
            orbit.orbitMouseButton = 2;
            orbit.enableMouseControl = false;
            orbit.enabled = true;
            locomotion.sceneCamera = camera;

            var ownerLookTarget = new GameObject("Owner Head Target");
            ownerLookTarget.transform.position = fixedCameraPosition + cameraObject.transform.forward * .18f;

            var ownerProvider = driver.gameObject.AddComponent<PetOwnerTargetProvider>();
            ownerProvider.windowCamera = camera;
            ownerProvider.ownerLookTarget = ownerLookTarget.transform;
            ownerProvider.sensors = sensorHub;
            ownerProvider.ownerDetected = true;
            ownerProvider.enableMouseFallback = false;
            ownerProvider.horizontalSpan = Mathf.Max(.48f, size * .68f);
            ownerProvider.verticalSpan = Mathf.Max(.44f, size * .56f);
            ownerProvider.verticalTrackingGain = 1.55f;
            experience.ownerTarget = ownerProvider;

            var groundTurn = driver.gameObject.AddComponent<PetGroundTurnController>();
            groundTurn.pet = driver;
            groundTurn.locomotion = locomotion;
            groundTurn.actorRoot = cat.transform;

            var attentionController = driver.gameObject.AddComponent<PetAttentionController>();
            attentionController.animator = animator;
            attentionController.pet = driver;
            attentionController.locomotion = locomotion;
            attentionController.groundTurn = groundTurn;
            attentionController.microMotion = microMotion;
            attentionController.ownerProvider = ownerProvider;
            attentionController.actorRoot = cat.transform;
            attentionController.ownerLookTarget = ownerLookTarget.transform;
            attentionController.modelForwardAxis = Vector3.left;
            attentionController.maxYaw = 44f;
            attentionController.maxLookUp = 32f;
            attentionController.maxLookDown = 27f;

            var petBox = driver.gameObject.AddComponent<PetBoxFrameController>();
            petBox.windowCamera = camera;
            petBox.actorRoot = cat.transform;
            petBox.locomotion = locomotion;
            petBox.homePosition = cat.transform.position;
            petBox.homeRotation = cat.transform.rotation;
            petBox.lockWindowCamera = false;
            petBox.floorHalfExtents = new Vector2(Mathf.Max(.48f, size * .55f),
                Mathf.Max(.42f, size * .72f));
            attentionController.petBox = petBox;
            locomotion.useRectangularBounds = true;
            locomotion.boxHalfExtents = petBox.floorHalfExtents;
            var lightObject = new GameObject("Key Light");
            var light = lightObject.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.4f;
            light.shadows = LightShadows.None;
            lightObject.transform.rotation = Quaternion.Euler(45, -35, 0);
            var fillObject = new GameObject("Fill Light");
            var fill = fillObject.AddComponent<Light>();
            fill.type = LightType.Directional;
            fill.intensity = .8f;
            fill.shadows = LightShadows.None;
            fillObject.transform.rotation = Quaternion.Euler(20, 145, 0);
            RenderSettings.ambientLight = new Color(.8f, .8f, .8f);
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("MyPet expanded behavior demo ready: " + ScenePath + " (" + matched.Length + " clips)");
        }

        [MenuItem("MyPet/Build Windows Demo")]
        public static void BuildWindows()
        {
            Build();
            string output = Path.GetFullPath(Path.Combine(Application.dataPath, "../../artifacts/demo/MyPetAlive.exe"));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var result = BuildPipeline.BuildPlayer(new[] { ScenePath }, output,
                BuildTarget.StandaloneWindows64, BuildOptions.None);
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Windows demo build failed: " + result.summary.result);
            Debug.Log("MY_PET_DEMO_EXE=" + output);
        }

        [MenuItem("MyPet/Build Interaction Experience Demo")]
        public static void BuildInteractionDemo()
        {
            Build();
            string output = Path.GetFullPath(Path.Combine(Application.dataPath,
                "../../artifacts/demo/MyPetInteractionDemo.exe"));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var result = BuildPipeline.BuildPlayer(new[] { ScenePath }, output,
                BuildTarget.StandaloneWindows64, BuildOptions.None);
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new Exception("Interaction demo build failed: " + result.summary.result);
            Debug.Log("MY_PET_INTERACTION_DEMO_EXE=" + output);
        }

        [MenuItem("MyPet/Build Projection Output")]
        public static void BuildProjectionOutput()
        {
            Build();
            PlayerSettings.defaultScreenWidth = 1280;
            PlayerSettings.defaultScreenHeight = 720;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.runInBackground = true;
            string configuredOutput = Environment.GetEnvironmentVariable("MYPET_PROJECTION_OUTPUT");
            string output = string.IsNullOrWhiteSpace(configuredOutput)
                ? Path.GetFullPath(Path.Combine(Application.dataPath,
                    "../../artifacts/projection/MyPetProjection.exe"))
                : Path.GetFullPath(configuredOutput);
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var result = BuildPipeline.BuildPlayer(new[] { ScenePath }, output,
                BuildTarget.StandaloneWindows64, BuildOptions.None);
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
            {
                if (Application.isBatchMode) EditorApplication.Exit(1);
                throw new Exception("Projection output build failed: " + result.summary.result);
            }
            Debug.Log("MYPET_PROJECTION_EXE=" + output);
            if (Application.isBatchMode) EditorApplication.Exit(0);
        }
    }
}
