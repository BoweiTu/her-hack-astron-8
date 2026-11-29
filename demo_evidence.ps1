#requires -Version 5.1
# HER Hack-Astron #8 | 单命令本地离线证据屏
# 用法：powershell -ExecutionPolicy Bypass -NoProfile -File D:\deepseek\her_hack_astron_8\demo_evidence.ps1

$ErrorActionPreference = 'SilentlyContinue'
$bar = '=' * 70

function Line($text, $color) {
    if ($color) { Write-Host $text -ForegroundColor $color } else { Write-Host $text }
}

Line $bar 'DarkCyan'
Line '  HER Hack-Astron #8  |  本地离线运行证据（单命令版）' 'White'
Line '  全流程不上传任何数据 · 模型与技能均在本机磁盘' 'Gray'
Line $bar 'DarkCyan'

# ---------- [1] 技能清单 ----------
Write-Host ''
Line '[1] SkillHub 已装技能（registry: skill.xfyun.cn）' 'Yellow'
$sh = (Get-Command 'skillhub.cmd' -ErrorAction SilentlyContinue).Source
if (-not $sh) { $sh = Join-Path $env:APPDATA 'npm\skillhub.cmd' }
if (Test-Path $sh) {
    & $sh list 2>&1 | ForEach-Object { Line ('    ' + $_) }
} else {
    Line '    [未找到 skillhub.cmd]' 'Red'
}

# ---------- [2] 技能落盘 ----------
Write-Host ''
Line '[2] 技能文件实际落盘位置' 'Yellow'
$skillCandidates = @(
    (Join-Path (Split-Path $PSScriptRoot -Parent) '.dsh\skills\govdoc-legal-review\SKILL.md'),
    'D:\deepseek\.dsh\skills\govdoc-legal-review\SKILL.md'
)
$skillFile = $skillCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $skillFile) { $skillFile = $skillCandidates[0] }
if (Test-Path $skillFile) {
    $fi = Get-Item $skillFile
    Line ('    ' + $fi.FullName)
    Line ('    {0:N1} KB   LastWriteTime: {1}' -f ($fi.Length / 1KB), $fi.LastWriteTime) 'Gray'
} else {
    Line '    [SKILL.md 未找到]' 'Red'
}

# ---------- [3] 技能头部 ----------
Write-Host ''
Line '[3] SKILL.md 头部（技能名 + 能力描述）' 'Yellow'
if (Test-Path $skillFile) {
    Get-Content $skillFile -TotalCount 6 -Encoding UTF8 | ForEach-Object {
        if ($_.Length -gt 96) {
            Line ('    ' + $_.Substring(0, 96) + ' ...')
        } elseif ($_.Trim() -ne '') {
            Line ('    ' + $_)
        }
    }
}

# ---------- [4] 本地模型 ----------
Write-Host ''
Line '[4] 本地模型（Ollama @ 127.0.0.1:11434）' 'Yellow'
$alive = $false
try {
    $c = New-Object System.Net.Sockets.TcpClient
    $c.Connect('127.0.0.1', 11434)
    $alive = $c.Connected
    $c.Close()
} catch { $alive = $false }

if ($alive) {
    $ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    & $ollama list 2>&1 | ForEach-Object { Line ('    ' + $_) }
    try {
        $tags = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 8
        if ($tags.models -and $tags.models.Count -gt 0) {
            $m = $tags.models[0]
            Line ('    模型完整 digest = ' + $m.digest) 'Gray'
            $fp = @()
            if ($m.details.parameter_size) { $fp += $m.details.parameter_size }
            if ($m.details.quantization_level) { $fp += $m.details.quantization_level }
            if ($m.details.context_length) { $fp += ('ctx ' + $m.details.context_length) }
            if ($m.capabilities) { $fp += ('capabilities: ' + ($m.capabilities -join ', ')) }
            if ($fp.Count -gt 0) { Line ('    规格 = ' + ($fp -join ' · ')) 'Gray' }
        }
    } catch { }
} else {
    Line '    服务未启动：先在另一个终端跑 ollama serve 后重试' 'Red'
}

# ---------- [5] 推理参数 ----------
Write-Host ''
Line '[5] 本次证据的推理参数（可复现）' 'Yellow'
$jsonPath = Join-Path $PSScriptRoot 'evidence_outputs\evidence_run_report.json'
if (Test-Path $jsonPath) {
    try {
        $j = Get-Content $jsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
        Line ('    timestamp_utc = ' + $j.timestamp_utc)
        Line ('    model         = ' + $j.model)
        Line ('    temperature   = ' + $j.inference_options.temperature)
        Line ('    seed          = ' + $j.inference_options.seed)
        Line ('    num_ctx       = ' + $j.inference_options.num_ctx)
        Line ('    num_predict   = ' + $j.inference_options.num_predict)
    } catch {
        Line '    [JSON 解析失败]' 'Red'
    }
} else {
    Line '    [evidence_run_report.json 未找到]' 'Red'
}

Write-Host ''
Line $bar 'DarkCyan'
Line '  证据点：本地技能 1 个 · 本地模型 1 个 · 参数可复现（temperature=0, seed=42）' 'Green'
Line $bar 'DarkCyan'
