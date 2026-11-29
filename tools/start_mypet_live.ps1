param(
    [string]$DecisionModel = "qwen3.7-flash",
    [switch]$LogPartialTranscripts
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot

if (-not $env:DASHSCOPE_API_KEY) {
    throw "Set DASHSCOPE_API_KEY in this PowerShell session first. Never store the key in this script."
}

$BaseUrl = $env:DASHSCOPE_BASE_URL
if (-not $BaseUrl) { $BaseUrl = $env:MYPET_LLM_BASE_URL }
if (-not $BaseUrl) {
    throw "Set DASHSCOPE_BASE_URL to the Bailian workspace HTTPS compatible-mode/v1 URL."
}

$Arguments = @(
    (Join-Path $PSScriptRoot "mypet_llm_gateway.py"),
    "--provider", "qwen",
    "--model", $DecisionModel,
    "--base-url", $BaseUrl,
    "--enable-asr",
    "--asr-base-url", $BaseUrl,
    "--asr-model", "qwen-audio-3.1-asr-flash-streaming"
)
if ($LogPartialTranscripts) { $Arguments += "--asr-log-partials" }

Push-Location $ProjectRoot
try {
    & python @Arguments
}
finally {
    Pop-Location
}
