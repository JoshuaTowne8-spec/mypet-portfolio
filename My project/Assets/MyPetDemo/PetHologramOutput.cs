using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Keeps the pet output black-backed and inside a configurable safe frame.
    /// Render Streaming can later capture this camera without changing pet logic.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public sealed class PetHologramOutput : MonoBehaviour
    {
        public Camera outputCamera;
        public Vector2Int targetResolution = new Vector2Int(1280, 720);
        public Vector2 targetAspect = new Vector2(16f, 9f);
        [Range(.5f, 1f)] public float safeScale = .88f;
        public bool forceStandaloneResolution;
        public bool applyBlackBackground = true;
        public bool mirrorHorizontally = true;

        private int lastWidth;
        private int lastHeight;

        private void Awake()
        {
            if (outputCamera == null) outputCamera = GetComponent<Camera>();
            foreach (string argument in System.Environment.GetCommandLineArgs())
            {
                if (argument == "--mirror-x") mirrorHorizontally = true;
                if (argument == "--no-mirror-x") mirrorHorizontally = false;
            }
            ApplyOutput();
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.M))
            {
                mirrorHorizontally = !mirrorHorizontally;
                Debug.Log("MYPET_OUTPUT_MIRROR_X=" + mirrorHorizontally);
            }
            if (lastWidth != Screen.width || lastHeight != Screen.height) ApplyOutput();
        }

        // Flip only the final camera image; sensor coordinates, rig and movement
        // remain in the same world space. This project uses the built-in pipeline.
        private void OnRenderImage(RenderTexture source, RenderTexture destination)
        {
            if (mirrorHorizontally)
                Graphics.Blit(source, destination, new Vector2(-1f, 1f), new Vector2(1f, 0f));
            else
                Graphics.Blit(source, destination);
        }

        public void ApplyOutput()
        {
            if (outputCamera == null) outputCamera = GetComponent<Camera>();
            if (outputCamera == null) return;
            if (applyBlackBackground)
            {
                outputCamera.clearFlags = CameraClearFlags.SolidColor;
                outputCamera.backgroundColor = Color.black;
            }

            float target = Mathf.Max(.1f, targetAspect.x) / Mathf.Max(.1f, targetAspect.y);
            float screen = Mathf.Max(1, Screen.width) / (float)Mathf.Max(1, Screen.height);
            Rect rect;
            if (screen > target)
            {
                float width = target / screen;
                rect = new Rect((1f - width) * .5f, 0f, width, 1f);
            }
            else
            {
                float height = screen / target;
                rect = new Rect(0f, (1f - height) * .5f, 1f, height);
            }
            float safe = Mathf.Clamp(safeScale, .5f, 1f);
            rect = new Rect(rect.x + rect.width * (1f - safe) * .5f,
                            rect.y + rect.height * (1f - safe) * .5f,
                            rect.width * safe, rect.height * safe);
            outputCamera.rect = rect;
            lastWidth = Screen.width;
            lastHeight = Screen.height;

#if !UNITY_EDITOR
            if (forceStandaloneResolution)
                Screen.SetResolution(Mathf.Max(320, targetResolution.x),
                                     Mathf.Max(240, targetResolution.y), false);
#endif
        }
    }
}
