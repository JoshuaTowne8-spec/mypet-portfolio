param(
    [int]$Camera = 0,
    [int]$Width = 1280,
    [int]$Height = 720,
    [double]$Fps = 15,
    [double]$HandNearArea = 0.035,
    [switch]$Preview
)

$ErrorActionPreference = "Stop"
$Arguments = @(
    (Join-Path $PSScriptRoot "mypet_camera_bridge.py"),
    "--camera", $Camera,
    "--width", $Width,
    "--height", $Height,
    "--fps", $Fps,
    "--hand-near-area", $HandNearArea
)
if ($Preview) { $Arguments += "--preview" }

& python @Arguments
