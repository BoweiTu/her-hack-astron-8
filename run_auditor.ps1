#requires -Version 5.1
# HER Hack-Astron #8 | 现场实机运行入口（一条命令）
# 用法：powershell -ExecutionPolicy Bypass -NoProfile -File D:\deepseek\her_hack_astron_8\run_auditor.ps1

$ErrorActionPreference = 'Continue'
$bar = '=' * 70
$proj = $PSScriptRoot
$jsonPath = Join-Path $proj 'evidence_outputs\evidence_run_report.json'

function Line($text, $color) {
    if ($color) { Write-Host $text -ForegroundColor $color } else { Write-Host $text }
}

Line $bar 'DarkCyan'
Line '  HER Hack-Astron #8  |  现场实机运行（本地 Spark-X2.6-4B 推理）' 'White'
Line $bar 'DarkCyan'

# ---------- [0] 环境自检 ----------
Write-Host ''
Line '[0] 环境自检' 'Yellow'

$alive = $false
try {
    $c = New-Object System.Net.Sockets.TcpClient
    $c.Connect('127.0.0.1', 11434)
    $alive = $c.Connected
    $c.Close()
} catch { $alive = $false }

if (-not $alive) {
    Line '    11434 未就绪，正在拉起 Ollama 服务...' 'Yellow'
    $ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
    Start-Process -FilePath $ollama -ArgumentList 'serve' -WindowStyle Hidden
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $c2 = New-Object System.Net.Sockets.TcpClient
            $c2.Connect('127.0.0.1', 11434)
            if ($c2.Connected) { $alive = $true; $c2.Close(); break }
        } catch {}
    }
}

if ($alive) { Line '    11434 = 已就绪' 'Green' } else { Line '    11434 = 启动失败，请手动运行 ollama serve' 'Red' }

if ($alive) {
    try {
        $psInfo = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/ps' -TimeoutSec 8
        if ($psInfo.models -and $psInfo.models.Count -gt 0) {
            Line ('    模型 = ' + ($psInfo.models | ForEach-Object { $_.name }) -join ', ') 'Green'
        } else {
            Line '    模型 = SparkLLM/Spark-X2.6-4B:q8_0（未加载，首次请求约 8 秒冷启动）' 'Gray'
        }
    } catch {}
}

Line ('    python = ' + (& python -c "import sys;print(sys.version.split()[0])" 2>&1)) 'Gray'

# ---------- [1] 开始推理 ----------
Write-Host ''
Line ('[1] 开始双轨提取 + 确定性核对（预计 90–100 秒）') 'Yellow'
Line ('-' * 70) 'DarkGray'
Write-Host ''

$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'

$sw = [System.Diagnostics.Stopwatch]::StartNew()
Set-Location $proj
& python spark_legal_auditor.py
$code = $LASTEXITCODE
$sw.Stop()

Write-Host ''
Line ('-' * 70) 'DarkGray'

if ($code -ne 0) {
    Line ('[失败] python 退出码 = ' + $code) 'Red'
    Line '  常见原因：模型未安装 / 服务中断 / 端口被占。' 'Red'
    exit $code
}

# ---------- [2] 结果汇总 ----------
Write-Host ''
Line '[2] 结果汇总（直接读本次生成的 JSON）' 'Yellow'
try {
    $j = Get-Content $jsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($j.timestamp_local) { Line ('    运行时间        = ' + $j.timestamp_local + '  (本机)') 'Green' }
    Line ('    timestamp_utc   = ' + $j.timestamp_utc) 'Gray'
    Line ('    model         = ' + $j.model) 'Gray'

    foreach ($key in $j.results.PSObject.Properties.Name) {
        $r = $j.results.$key
        $ca = $r.checklist_audit
        Line ('    ' + $key) 'White'
        Line ('        清单: {0}/{1} 通过，抓错 {2}' -f $ca.passed_items, $ca.total_items, $ca.failed_items)
        if ($r.indicator_audit) {
            $ia = $r.indicator_audit
            Line ('        指标: {0}/{1} 核对通过，证据齐备度 {2}，越权拦截 {3}' -f $ia.passed, $ia.total, $ia.evidence_score, $ia.failed)
        }
    }
} catch {
    Line '    [JSON 读取失败]' 'Red'
}

Line ('    实际耗时 = {0:N1} 秒（含模型冷启动）' -f $sw.Elapsed.TotalSeconds) 'Green'
Line ('    产物目录 = ' + (Join-Path $proj 'evidence_outputs')) 'Gray'

Write-Host ''
Line $bar 'DarkCyan'
Line '  现场运行完成：全部结论由本地模型 + 确定性代码产出，未联网' 'Green'
Line $bar 'DarkCyan'
