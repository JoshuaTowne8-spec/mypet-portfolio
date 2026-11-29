using System;
using System.Collections.Concurrent;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;
using UnityEngine;

namespace MyPetDemo
{
    /// <summary>
    /// Hardware-neutral sensor input. Real device plugins, MediaPipe, serial bridges,
    /// or the built-in UDP bridge all write into the same small API.
    /// </summary>
    public sealed class PetSensorHub : MonoBehaviour
    {
        public enum SensorEventKind
        {
            TouchStart,
            TouchHold,
            TouchEnd,
            OwnerApproaching,
            OwnerNear,
            OwnerLeaving,
            HandFocusStart,
            HandFocusEnd,
            SoundDetected,
            LoudSound,
            SensorOnline,
            SensorOffline
        }

        public struct SensorEvent
        {
            public SensorEventKind kind;
            public float value;
            public string source;
            public float occurredAt;
        }

        [Serializable]
        private sealed class SensorPacket
        {
            public string type;
            public int seq;
            public int ts_ms;
            public float distance_m;
            public bool touch;
            public float touch_strength;
            public int touch_mask;
            public float audio_rms;
            public bool name_detected;
            public bool face_detected;
            public float face_x;
            public float face_y;
            public float face_confidence;
            public float distance;
            public float level;
            public bool nameDetected;
            public string zone;
            public float strength;
            public bool detected;
            public float x;
            public float y;
            public float confidence;
            public bool hand_detected;
            public bool hand_near;
            public float hand_x;
            public float hand_y;
            public float hand_confidence;
            public float hand_area;
        }

        [Header("Network bridge")]
        public bool listenForUdp;
        public int udpPort = 27842;
        public bool logNormalizedEvents = true;

        [Header("Event normalization")]
        [Range(1, 6)] public int touchDebounceFrames = 2;
        [Min(.1f)] public float touchHoldSeconds = 1f;
        [Min(.05f)] public float ownerNearMeters = .4f;
        [Min(.1f)] public float ownerLeavingMeters = 1.2f;
        [Min(.02f)] public float approachDeltaMeters = .12f;
        [Range(0f, 1f)] public float soundThreshold = .35f;
        [Range(0f, 1f)] public float loudSoundThreshold = .92f;
        [Range(1, 6)] public int soundAttackFrames = 2;
        [Min(.25f)] public float sensorTimeoutSeconds = 1.5f;

        [Header("Latest fused inputs (read only at runtime)")]
        public float tofDistanceMeters = 3f;
        [Range(0f, 1f)] public float microphoneLevel;
        [Range(0f, 1f)] public float nameConfidence;
        public string touchZone = "none";
        [Range(0f, 1f)] public float touchStrength;
        public bool touchDetected;
        public bool faceDetected;
        [Range(-1f, 1f)] public float faceX;
        [Range(-1f, 1f)] public float faceY;
        [Range(0f, 1f)] public float faceConfidence;
        public bool handDetected;
        public bool handNear;
        [Range(-1f, 1f)] public float handX;
        [Range(-1f, 1f)] public float handY;
        [Range(0f, 1f)] public float handConfidence;
        [Range(0f, 1f)] public float handArea;

        public int NameEventSerial { get; private set; }
        public int TouchEventSerial { get; private set; }
        public int PacketCount { get; private set; }
        public int LastSequence { get; private set; } = -1;
        public string LastPacketSource { get; private set; } = "simulation";
        public string LastNormalizedEvent { get; private set; } = "none";
        public bool SensorOnline { get; private set; }
        public bool OwnerIsNear { get; private set; }

        public event Action<SensorEvent> NormalizedEvent;

        private float tofAt = -100f;
        private float micAt = -100f;
        private float touchAt = -100f;
        private float faceAt = -100f;
        private float handAt = -100f;
        private float lastUdpAt = -100f;
        private int tofSampleSerial;
        private int micSampleSerial;
        private int normalizedTofSerial = -1;
        private int normalizedMicSerial = -1;
        private bool distanceInitialized;
        private float previousDistance;
        private bool ownerPresent;
        private float nextApproachEventAt;
        private bool touchCandidate;
        private int touchCandidateFrames;
        private bool stableTouch;
        private float stableTouchAt;
        private bool touchHoldSent;
        private bool soundActive;
        private bool loudSoundActive;
        private bool handFocusActive;
        private int soundAttackCount;
        private int loudSoundAttackCount;
        private UdpClient udp;
        private Thread receiverThread;
        private volatile bool receiverRunning;
        private readonly ConcurrentQueue<string> receivedPackets = new ConcurrentQueue<string>();

        public bool TofFresh => Time.unscaledTime - tofAt < 1.5f;
        public bool MicrophoneFresh => Time.unscaledTime - micAt < 1.2f;
        public bool TouchFresh => Time.unscaledTime - touchAt < 1.4f;
        public bool FaceFresh => faceDetected && Time.unscaledTime - faceAt < 2.4f;
        public bool HandFresh => handDetected && Time.unscaledTime - handAt < .45f;
        public bool HandNearFresh => HandFresh && handNear && handConfidence >= .5f;
        public bool CameraFresh => Time.unscaledTime - Mathf.Max(faceAt, handAt) < .55f;
        public bool UdpRunning => receiverRunning;

        private void Start()
        {
            var arguments = Environment.GetCommandLineArgs();
            for (int i = 0; i < arguments.Length; i++)
            {
                if (arguments[i] == "--sensor-udp") listenForUdp = true;
                if (arguments[i] == "--sensor-port" && i + 1 < arguments.Length &&
                    int.TryParse(arguments[i + 1], out int port)) udpPort = Mathf.Clamp(port, 1024, 65535);
            }
            if (listenForUdp) StartUdp();
        }

        private void Update()
        {
            while (receivedPackets.TryDequeue(out var json))
            {
                try
                {
                    ApplyPacket(JsonUtility.FromJson<SensorPacket>(json), "udp");
                    PacketCount++;
                    lastUdpAt = Time.unscaledTime;
                }
                catch (Exception exception)
                {
                    Debug.LogWarning("Ignored malformed pet sensor packet: " + exception.Message);
                }
            }

            if (!MicrophoneFresh)
            {
                microphoneLevel = Mathf.MoveTowards(microphoneLevel, 0f, Time.unscaledDeltaTime * 2f);
                nameConfidence = 0f;
            }
            if (!TouchFresh)
            {
                touchDetected = false;
                touchStrength = 0f;
                touchZone = "none";
            }
            if (faceDetected && !FaceFresh)
            {
                faceDetected = false;
                faceConfidence = 0f;
            }
            if (handDetected && !HandFresh)
            {
                handDetected = false;
                handNear = false;
                handConfidence = 0f;
                handArea = 0f;
            }

            UpdateNormalizedEvents();
        }

        public void SubmitToF(float meters, string source = "simulation")
        {
            tofDistanceMeters = Mathf.Clamp(meters, .05f, 8f);
            tofAt = Time.unscaledTime;
            tofSampleSerial++;
            LastPacketSource = source;
        }

        public void SubmitMicrophone(float level, bool detectedName = false,
            float detectedNameConfidence = 1f, string source = "simulation")
        {
            microphoneLevel = Mathf.Clamp01(level);
            micAt = Time.unscaledTime;
            micSampleSerial++;
            LastPacketSource = source;
            if (detectedName)
            {
                nameConfidence = Mathf.Clamp01(detectedNameConfidence);
                NameEventSerial++;
            }
        }

        public void SubmitTouch(string zone, float strength = 1f, string source = "simulation")
        {
            SetTouchSample(strength > 0f, zone, strength, source);
        }

        /// <summary>Normalized camera target: x/y are -1..1, with 0/0 at image centre.</summary>
        public void SubmitFaceTarget(bool detected, float normalizedX, float normalizedY,
            float confidence = 1f, string source = "simulation")
        {
            faceDetected = detected;
            faceX = Mathf.Clamp(normalizedX, -1f, 1f);
            faceY = Mathf.Clamp(normalizedY, -1f, 1f);
            faceConfidence = detected ? Mathf.Clamp01(confidence) : 0f;
            faceAt = Time.unscaledTime;
            LastPacketSource = source;
        }

        /// <summary>Normalized hand target. A near hand temporarily has attention priority over the face.</summary>
        public void SubmitHandTarget(bool detected, bool near, float normalizedX, float normalizedY,
            float confidence = 1f, float area = 0f, string source = "simulation")
        {
            handDetected = detected;
            handNear = detected && near;
            handX = Mathf.Clamp(normalizedX, -1f, 1f);
            handY = Mathf.Clamp(normalizedY, -1f, 1f);
            handConfidence = detected ? Mathf.Clamp01(confidence) : 0f;
            handArea = detected ? Mathf.Clamp01(area) : 0f;
            handAt = Time.unscaledTime;
            LastPacketSource = source;
        }

        public void ClearPresence(string source = "simulation")
        {
            SubmitToF(5f, source);
            SubmitFaceTarget(false, 0f, 0f, 0f, source);
            SubmitHandTarget(false, false, 0f, 0f, 0f, 0f, source);
        }

        public void SetUdpEnabled(bool enabled)
        {
            listenForUdp = enabled;
            if (enabled) StartUdp();
            else StopUdp();
        }

        private void ApplyPacket(SensorPacket packet, string source)
        {
            if (packet == null || string.IsNullOrWhiteSpace(packet.type)) return;
            switch (packet.type.Trim().ToLowerInvariant())
            {
                case "sensor_frame":
                    LastSequence = packet.seq;
                    SubmitToF(packet.distance_m, source);
                    SubmitMicrophone(packet.audio_rms, packet.name_detected,
                        packet.name_detected ? 1f : 0f, source);
                    SetTouchSample(packet.touch, "body", packet.touch_strength, source);
                    if (packet.face_detected || packet.face_confidence > 0f)
                        SubmitFaceTarget(packet.face_detected, packet.face_x, packet.face_y,
                            packet.face_confidence, source);
                    break;
                case "tof":
                    SubmitToF(packet.distance, source);
                    break;
                case "mic":
                case "microphone":
                    SubmitMicrophone(packet.level, packet.nameDetected, packet.confidence, source);
                    break;
                case "touch":
                    SetTouchSample(packet.strength > 0f, packet.zone, packet.strength, source);
                    break;
                case "face":
                case "camera":
                    SubmitFaceTarget(packet.detected, packet.x, packet.y, packet.confidence, source);
                    SubmitHandTarget(packet.hand_detected, packet.hand_near,
                        packet.hand_x, packet.hand_y, packet.hand_confidence, packet.hand_area, source);
                    break;
                case "leave":
                    ClearPresence(source);
                    break;
            }
        }

        private void SetTouchSample(bool detected, string zone, float strength, string source)
        {
            touchDetected = detected;
            touchZone = detected
                ? (string.IsNullOrWhiteSpace(zone) ? "body" : zone.Trim().ToLowerInvariant())
                : "none";
            touchStrength = detected ? Mathf.Clamp01(strength <= 0f ? 1f : strength) : 0f;
            touchAt = Time.unscaledTime;
            LastPacketSource = source;
        }

        private void UpdateNormalizedEvents()
        {
            bool udpNow = Time.unscaledTime - lastUdpAt <= sensorTimeoutSeconds;
            if (udpNow != SensorOnline)
            {
                SensorOnline = udpNow;
                Raise(udpNow ? SensorEventKind.SensorOnline : SensorEventKind.SensorOffline, 0f);
            }

            bool handFocusNow = HandNearFresh;
            if (handFocusNow != handFocusActive)
            {
                handFocusActive = handFocusNow;
                Raise(handFocusNow ? SensorEventKind.HandFocusStart : SensorEventKind.HandFocusEnd,
                    handFocusNow ? handArea : 0f);
            }

            bool rawTouch = TouchFresh && touchDetected;
            if (rawTouch == touchCandidate) touchCandidateFrames++;
            else
            {
                touchCandidate = rawTouch;
                touchCandidateFrames = 1;
            }
            if (touchCandidateFrames >= touchDebounceFrames && stableTouch != touchCandidate)
            {
                stableTouch = touchCandidate;
                if (stableTouch)
                {
                    stableTouchAt = Time.unscaledTime;
                    touchHoldSent = false;
                    TouchEventSerial++;
                    Raise(SensorEventKind.TouchStart, touchStrength);
                }
                else Raise(SensorEventKind.TouchEnd, 0f);
            }
            if (stableTouch && !touchHoldSent && Time.unscaledTime - stableTouchAt >= touchHoldSeconds)
            {
                touchHoldSent = true;
                Raise(SensorEventKind.TouchHold, touchStrength);
            }

            if (normalizedTofSerial != tofSampleSerial)
            {
                normalizedTofSerial = tofSampleSerial;
                float current = tofDistanceMeters;
                if (!distanceInitialized)
                {
                    previousDistance = current;
                    ownerPresent = current < ownerLeavingMeters;
                    OwnerIsNear = current < ownerNearMeters;
                    distanceInitialized = true;
                }
                else
                {
                    if (previousDistance - current >= approachDeltaMeters &&
                        Time.unscaledTime >= nextApproachEventAt)
                    {
                        nextApproachEventAt = Time.unscaledTime + 1f;
                        Raise(SensorEventKind.OwnerApproaching, current);
                    }
                    bool near = current < ownerNearMeters;
                    if (near && !OwnerIsNear) Raise(SensorEventKind.OwnerNear, current);
                    OwnerIsNear = near;
                    bool present = current < ownerLeavingMeters;
                    if (!present && ownerPresent) Raise(SensorEventKind.OwnerLeaving, current);
                    ownerPresent = present;
                    previousDistance = current;
                }
            }

            if (normalizedMicSerial != micSampleSerial)
            {
                normalizedMicSerial = micSampleSerial;
                float level = microphoneLevel;
                soundAttackCount = level >= soundThreshold ? soundAttackCount + 1 : 0;
                loudSoundAttackCount = level >= loudSoundThreshold ? loudSoundAttackCount + 1 : 0;
                if (!soundActive && soundAttackCount >= soundAttackFrames)
                {
                    soundActive = true;
                    Raise(SensorEventKind.SoundDetected, level);
                }
                else if (soundActive && level < soundThreshold * .6f) soundActive = false;
                if (!loudSoundActive && loudSoundAttackCount >= soundAttackFrames)
                {
                    loudSoundActive = true;
                    Raise(SensorEventKind.LoudSound, level);
                }
                else if (loudSoundActive && level < loudSoundThreshold * .7f) loudSoundActive = false;
            }
        }

        private void Raise(SensorEventKind kind, float value)
        {
            LastNormalizedEvent = kind.ToString();
            var sensorEvent = new SensorEvent
            {
                kind = kind,
                value = value,
                source = LastPacketSource,
                occurredAt = Time.unscaledTime
            };
            NormalizedEvent?.Invoke(sensorEvent);
            if (logNormalizedEvents)
                Debug.Log("MYPET_SENSOR_EVENT " + kind + " value=" + value.ToString("0.000") +
                          " source=" + LastPacketSource);
        }

        private void StartUdp()
        {
            if (receiverRunning) return;
            try
            {
                udp = new UdpClient(udpPort);
                udp.Client.ReceiveTimeout = 500;
                receiverRunning = true;
                receiverThread = new Thread(ReceiveLoop) { IsBackground = true, Name = "MyPet Sensor UDP" };
                receiverThread.Start();
                Debug.Log("MyPet sensor UDP listening on port " + udpPort);
            }
            catch (Exception exception)
            {
                receiverRunning = false;
                Debug.LogWarning("Could not start sensor UDP: " + exception.Message);
            }
        }

        private void ReceiveLoop()
        {
            var remote = new IPEndPoint(IPAddress.Any, 0);
            while (receiverRunning)
            {
                try
                {
                    byte[] bytes = udp.Receive(ref remote);
                    receivedPackets.Enqueue(Encoding.UTF8.GetString(bytes));
                }
                catch (SocketException) { }
                catch (ObjectDisposedException) { break; }
                catch (Exception exception)
                {
                    receivedPackets.Enqueue("{\"type\":\"invalid\",\"zone\":\"" +
                        exception.GetType().Name + "\"}");
                }
            }
        }

        private void StopUdp()
        {
            receiverRunning = false;
            try { udp?.Close(); } catch { }
            udp = null;
            receiverThread = null;
        }

        private void OnDisable() => StopUdp();
        private void OnApplicationQuit() => StopUdp();
    }
}
