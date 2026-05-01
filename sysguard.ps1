<#
.SYNOPSIS
    sysguard.ps1 — 通用系统健康巡检脚本 (PowerShell)
.DESCRIPTION
    检查工作空间状态、网关进程 (端口 18789)、Git 状态、腾讯财经 API。
    独立运行，无需第三方依赖。
.NOTES
    通用版本，可适配任意 OpenClaw 部署。
    使用示例: powershell -ExecutionPolicy Bypass -File sysguard.ps1
#>

$startTime = Get-Date

function Write-Header {
    param([string]$Title)
    Write-Host "`n$Title" -ForegroundColor Cyan
    Write-Host ("-" * 40) -ForegroundColor DarkGray
}

function Write-Result {
    param([string]$Status, [string]$Message, [string]$Color = "Green")
    Write-Host "  $Status $Message" -ForegroundColor $Color
}

function Get-SizeString {
    param([long]$Bytes)
    if ($Bytes -ge 1GB) { return "$([math]::Round($Bytes/1GB, 2))GB" }
    if ($Bytes -ge 1MB) { return "$([math]::Round($Bytes/1MB, 2))MB" }
    if ($Bytes -ge 1KB) { return "$([math]::Round($Bytes/1KB, 2))KB" }
    return "${Bytes}B"
}

function Check-Workspace {
    Write-Header "工作空间检查"

    $ws = Split-Path -Parent $PSCommandPath

    try {
        $files = Get-ChildItem $ws -Recurse -File -ErrorAction Stop |
            Where-Object { $_.FullName -notmatch "\\.git" -and
                           $_.FullName -notmatch "node_modules" -and
                           $_.FullName -notmatch "__pycache__" }

        $fileCount = $files.Count
        $totalSize = ($files | Measure-Object -Property Length -Sum).Sum

        Write-Result "[OK]" ("文件总数: $fileCount") "Yellow"
        Write-Result "[OK]" ("总大小:   $(Get-SizeString $totalSize)") "Yellow"

        $typeCount = $files | Group-Object Extension | Sort-Object Count -Descending |
            Select-Object -First 5
        Write-Host "  文件类型 Top 5:" -ForegroundColor DarkGray
        foreach ($t in $typeCount) {
            $ext = if ([string]::IsNullOrEmpty($t.Name)) { "(无后缀)" } else { $t.Name }
            Write-Host ("    {0,-12}  {1} 个" -f $ext, $t.Count) -ForegroundColor DarkGray
        }
    } catch {
        Write-Result "[FAIL]" ("工作空间检查异常: $($_.Exception.Message)") "Red"
    }
}

function Check-Gateway {
    Write-Header "网关进程检查 (端口 18789)"

    try {
        # Method 1: HTTP health check
        try {
            $resp = Invoke-WebRequest -Uri "http://127.0.0.1:18789/health" `
                -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
            Write-Result "[OK]" ("网关响应正常 (HTTP $($resp.StatusCode))") "Green"
            $script:gatewayOk = $true
            return
        } catch {
            # Continue to next method
        }

        # Method 2: netstat
        $connections = netstat -ano | Select-String "LISTENING" |
            Where-Object { $_ -match ":18789\s+" }

        if ($connections.Count -gt 0) {
            Write-Result "[OK]" "网关进程运行中" "Green"
            foreach ($conn in $connections) {
                $parts = $conn.ToString().Trim() -split '\s+'
                $addr = $parts[1]
                $pid = $parts[-1]
                Write-Host ("     PID {0,-6} {1}" -f $pid, $addr) -ForegroundColor DarkGray
            }
            $script:gatewayOk = $true
            return
        }

        # Method 3: Check Node.js process
        $nodeProcesses = Get-Process node -ErrorAction SilentlyContinue
        if ($nodeProcesses.Count -gt 0) {
            Write-Result "[OK]" ("Node.js 进程运行中 ({0} 个)" -f $nodeProcesses.Count) "Green"
            $script:gatewayOk = $true
            return
        }

        Write-Result "[WARN]" "未发现监听 18789 端口的进程" "Red"
        Write-Host "  [WARN] 网关可能未运行！" -ForegroundColor Red -BackgroundColor Black
        $script:gatewayOk = $false

    } catch {
        Write-Result "[WARN]" ("网关检查异常: $($_.Exception.Message)") "Red"
        $script:gatewayOk = $null
    }
}

function Check-TencentAPI {
    Write-Header "腾讯财经API测试 (示例: sh600519 贵州茅台)"

    $symbols = @{
        "sh600519" = "贵州茅台"
    }

    $successCount = 0
    $failCount = 0

    foreach ($code in $symbols.Keys) {
        $name = $symbols[$code]
        $url = "https://qt.gtimg.cn/q=$code"

        try {
            $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 10 -Headers @{
                "User-Agent" = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            } -ErrorAction Stop

            $data = $response.Content
            if ($data -and $data.Trim()) {
                $parts = $data -split "~"
                if ($parts.Count -gt 35) {
                    $price = $parts[3]
                    $change = $parts[32]
                    $high = $parts[33]
                    $low = $parts[34]
                    Write-Result "[OK]" ("{0,-8} ({1}): 当前 {2,-8} 涨跌 {3,-6}% 高 {4,-8} 低 {5}" -f $name, $code, $price, $change, $high, $low) "Green"
                } else {
                    Write-Result "[OK]" ("{0,-8} ({1}): 数据可达" -f $name, $code) "Green"
                }
                $successCount++
            } else {
                Write-Result "[FAIL]" ("{0,-8} ({1}): 返回空数据" -f $name, $code) "Red"
                $failCount++
            }
        } catch {
            Write-Result "[FAIL]" ("{0,-8} ({1}): {2}" -f $name, $code, $_.Exception.Message) "Red"
            $failCount++
        }
    }

    $total = $successCount + $failCount
    if ($failCount -eq 0) {
        Write-Result "[PASS]" ("全部 {0}/{1} API测试通过" -f $successCount, $total) "Green"
        $script:apiOk = $true
    } elseif ($successCount -gt 0) {
        Write-Result "[WARN]" ("部分通过 ({0}/{1})" -f $successCount, $total) "Yellow"
        $script:apiOk = $true
    } else {
        Write-Result "[FAIL]" ("全部 {0}/{1} API测试失败" -f $failCount, $total) "Red"
        Write-Result "[FAIL]" "腾讯财经API不可用！" "Red"
        $script:apiOk = $false
    }
}

function Check-GitStatus {
    Write-Header "Git仓库状态"

    $ws = Split-Path -Parent $PSCommandPath

    try {
        # Check if inside Git repo
        $isRepo = git -C $ws rev-parse --is-inside-work-tree 2>$null
        if (-not $isRepo) {
            Write-Result "[FAIL]" "不是Git仓库" "Red"
            $script:gitOk = $false
            return
        }

        $branch = git -C $ws rev-parse --abbrev-ref HEAD
        $lastCommit = git -C $ws log -1 --format="%s (%ar)"
        $status = git -C $ws status --porcelain

        Write-Result "[OK]" ("分支:     {0}" -f $branch) "Yellow"
        Write-Result "[OK]" ("最新提交: {0}" -f $lastCommit) "Yellow"

        if ([string]::IsNullOrEmpty($status)) {
            Write-Result "[OK]" "工作区:   干净" "Green"
        } else {
            $lines = $status -split "`n" | Where-Object { $_ -ne "" }
            $untracked = ($lines | Where-Object { $_ -match "^\?\?" }).Count
            $modified = ($lines | Where-Object { $_ -match "^ M" }).Count
            $staged = ($lines | Where-Object { $_ -match "^M " }).Count
            Write-Result "[WARN]" "工作区:   有未提交更改" "Yellow"
            Write-Host ("    未跟踪: {0}, 修改: {1}, 暂存: {2}" -f $untracked, $modified, $staged) -ForegroundColor DarkGray
        }

        $script:gitOk = $true

    } catch {
        Write-Result "[FAIL]" ("Git检查失败: {0}" -f $_.Exception.Message) "Red"
        $script:gitOk = $false
    }
}

# ====== 主入口 ======

Clear-Host
Write-Host ("=" * 52) -ForegroundColor Cyan
Write-Host "  系统健康巡检" -ForegroundColor Cyan
Write-Host "  $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor DarkGray
Write-Host ("=" * 52) -ForegroundColor Cyan

# 1. 系统信息
Write-Header "系统信息"
try {
    Write-Result "[OK]" ("系统:     {0} {1} ({2})" -f [Environment]::OSVersion.Platform,
                         [Environment]::OSVersion.Version.Major,
                         [Environment]::Is64BitOperatingSystem) "DarkGray"
    Write-Result "[OK]" ("PowerShell: {0}" -f $PSVersionTable.PSVersion) "DarkGray"
    Write-Result "[OK]" ("主机名:   {0}" -f [System.Net.Dns]::GetHostName()) "DarkGray"
    Write-Result "[OK]" ("时间:     {0}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss')) "DarkGray"
} catch {
    Write-Result "[WARN]" ("系统信息获取异常: {0}" -f $_.Exception.Message) "Red"
}

# 2. 工作空间
Check-Workspace

# 3. Git
$script:gitOk = $false
Check-GitStatus

# 4. 网关
$script:gatewayOk = $false
Check-Gateway

# 5. API
$script:apiOk = $false
Check-TencentAPI

# 6. 摘要
Write-Host "`n" + ("=" * 52) -ForegroundColor Cyan
Write-Host "  健康摘要" -ForegroundColor Cyan
Write-Host ("=" * 52) -ForegroundColor Cyan

$score = 100
$items = @()

if ($script:gatewayOk) {
    $items += "[OK] 网关运行中"
} else {
    $items += "[WARN] 网关可能离线"
    $score -= 30
}

if ($script:apiOk) {
    $items += "[OK] 腾讯API正常"
} else {
    $items += "[FAIL] 腾讯API异常"
    $score -= 25
}

if ($script:gitOk) {
    $items += "[OK] Git仓库正常"
} else {
    $items += "[FAIL] Git仓库异常"
    $score -= 15
}

$score = [math]::Max(0, $score)

foreach ($item in $items) {
    Write-Host "  $item" -ForegroundColor White
}

$elapsed = [math]::Round((Get-Date).Subtract($startTime).TotalSeconds, 1)

if ($score -ge 90) {
    $scoreColor = "Green"
} elseif ($score -ge 60) {
    $scoreColor = "Yellow"
} else {
    $scoreColor = "Red"
}

Write-Host "`n  健康评分: $score/100" -ForegroundColor $scoreColor
Write-Host "  耗时:     ${elapsed}秒" -ForegroundColor DarkGray
Write-Host "`n"

if ($score -ge 90) {
    Write-Host "  系统运行良好。" -ForegroundColor Green
} elseif ($score -ge 60) {
    Write-Host "  系统基本正常，部分功能需关注。" -ForegroundColor Yellow
} else {
    Write-Host "  系统健康状况不佳，建议排查。" -ForegroundColor Red -BackgroundColor Black
}

Write-Host ("=" * 52) -ForegroundColor Cyan
