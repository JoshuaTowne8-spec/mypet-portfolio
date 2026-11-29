# Validation · 2026-11-29

- Web prototype: 42 routes rendered, no broken internal route targets; questionnaire persistence passed (`node tools/test_prototype.js`).
- Offline Python tests: 5 audio protocol/ASR + 18 gateway decision + 5 camera bridge checks passed (28 total).
- All five existing Windows executables were launched individually with `-batchmode -nographics`, stayed alive for 5 seconds, and loaded Unity 2022.3.36f1 / managed assemblies before being stopped by the check.
- Headless startup logs contain expected shader warnings from the Null graphics device. This check does not verify graphical output, every interaction, real hardware, cloud ASR, or model APIs.
- Runtime ZIP preserves each executable, its matching Data directory, UnityPlayer.dll and MonoBleedingEdge dependencies. Runtime file hashes are supplied separately.
- Public firmware copies replace local Wi-Fi SSID/password with placeholders. Local originals remain unchanged.
- Third-party model/animation source files and machine caches are deliberately omitted from the public source; rebuilding the Unity visual scene requires separately licensed assets.
