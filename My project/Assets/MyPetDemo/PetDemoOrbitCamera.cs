using UnityEngine;

namespace MyPetDemo
{
    public sealed class PetDemoOrbitCamera : MonoBehaviour
    {
        public Vector3 target = new Vector3(0, 0.35f, 0);
        public Transform followTarget;
        public float followHeight = .35f;
        public float followResponsiveness = 5f;
        public float distance = 2.2f;
        public float yaw = 30f;
        public float pitch = 12f;
        public bool enableMouseControl = false;
        public int orbitMouseButton = 2;
        public KeyCode resetViewKey = KeyCode.C;

        private Vector3 homeTarget;
        private float homeDistance;
        private float homeYaw;
        private float homePitch;

        private void Start()
        {
            homeTarget = target;
            homeDistance = distance;
            homeYaw = yaw;
            homePitch = pitch;
        }

        private void LateUpdate()
        {
            if (followTarget != null)
            {
                Vector3 desiredTarget = followTarget.position + Vector3.up * followHeight;
                float blend = 1f - Mathf.Exp(-followResponsiveness * Time.unscaledDeltaTime);
                target = Vector3.Lerp(target, desiredTarget, blend);
            }
            if (Input.GetKeyDown(resetViewKey))
            {
                target = homeTarget;
                distance = homeDistance;
                yaw = homeYaw;
                pitch = homePitch;
            }
            if (enableMouseControl)
            {
                if (Input.GetMouseButton(orbitMouseButton) && IsInsidePetViewport(Input.mousePosition))
                {
                    yaw += Input.GetAxis("Mouse X") * 4f;
                    pitch = Mathf.Clamp(pitch - Input.GetAxis("Mouse Y") * 3f, -10f, 75f);
                }
                if (IsInsidePetViewport(Input.mousePosition))
                    distance = Mathf.Clamp(distance - Input.mouseScrollDelta.y * .15f, .6f, 6f);
            }
            var rotation = Quaternion.Euler(pitch, yaw, 0);
            transform.position = target + rotation * (Vector3.back * distance);
            transform.rotation = rotation;
        }

        private static bool IsInsidePetViewport(Vector3 mouse)
        {
            float panelWidth = Mathf.Min(430f, Screen.width * .42f);
            return mouse.x > 24f && mouse.x < Screen.width - panelWidth - 30f;
        }
    }
}
