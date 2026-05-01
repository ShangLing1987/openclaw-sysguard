# OpenClaw 网关稳定性保障方案

通用网关守护与自愈方案，适用所有 OpenClaw 部署。

---

## 1. 问题概述

OpenClaw 网关长期运行时可能遇到的问题：

| 问题 | 表现 | 影响 |
|------|------|------|
| 进程意外退出 | 无法连接网关 | 完全不可用 |
| 端口被占用 | 启动冲突 | 网关不可访问 |
| 内存泄漏 | 占用持续增长 | 系统响应变慢 |
| 网络闪断 | API 调用超时 | 间歇性不可用 |
| 配置变更未生效 | 功能异常 | 局部功能故障 |

---

## 2. 守护方案

### 2.1 方案 A：PowerShell 守护脚本

适合 Windows 环境，无需额外安装。

```powershell
# gateway_watchdog.ps1
$gatewayPort = 18789
$logFile = "$env:USERPROFILE\openclaw\logs\watchdog.log"
$checkInterval = 60  # 秒

function Write-Log {
    param([string]$Message)
    $time = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "$time $Message" | Out-File -FilePath $logFile -Append
}

while ($true) {
    # 检查端口是否监听
    $listening = netstat -ano | Select-String "LISTENING" | Where-Object { $_ -match ":$gatewayPort\s+" }
    
    if (-not $listening) {
        Write-Log "[WARN] 网关端口 $gatewayPort 未监听，尝试重启..."
        
        # 清理残留进程
        Get-Process openclaw -ErrorAction SilentlyContinue | Stop-Process -Force
        
        Start-Sleep -Seconds 5
        
        # 启动网关
        try {
            $proc = Start-Process -FilePath "openclaw" -ArgumentList "gateway start" `
                -NoNewWindow -PassThru
            Write-Log "[OK] 网关已启动 (PID: $($proc.Id))"
        } catch {
            Write-Log "[FAIL] 网关启动失败: $_"
        }
    }
    
    Start-Sleep -Seconds $checkInterval
}
```

### 2.2 方案 B：Python 守护脚本

跨平台方案，需要 Python 3.6+。

```python
#!/usr/bin/env python3
"""OpenClaw 网关守护进程"""

import os
import sys
import time
import socket
import subprocess
import logging
from datetime import datetime

GATEWAY_PORT = 18789
CHECK_INTERVAL = 60  # 秒
LOG_FILE = os.path.expanduser("~/.openclaw/logs/watchdog.log")


def setup_logging():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    logging.basicConfig(
        filename=LOG_FILE,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def is_port_open(port, host="127.0.0.1"):
    """Check if a TCP port is listening."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(3)
        return sock.connect_ex((host, port)) == 0


def restart_gateway():
    """Attempt to restart the OpenClaw gateway."""
    logging.warning("Gateway not responding, attempting restart...")

    try:
        subprocess.run(
            ["openclaw", "gateway", "stop"],
            timeout=10, capture_output=True
        )
    except Exception:
        pass

    time.sleep(5)

    try:
        result = subprocess.run(
            ["openclaw", "gateway", "start"],
            timeout=30, capture_output=True, text=True
        )
        logging.info(f"Gateway start result: {result.stdout.strip() or result.stderr.strip()}")
        return result.returncode == 0
    except Exception as e:
        logging.error(f"Gateway restart failed: {e}")
        return False


def main():
    setup_logging()
    logging.info("Gateway watchdog started")

    consecutive_failures = 0
    max_failures_before_escalate = 3

    while True:
        if is_port_open(GATEWAY_PORT):
            consecutive_failures = 0
        else:
            consecutive_failures += 1
            logging.warning(f"Port {GATEWAY_PORT} not open (failure #{consecutive_failures})")

            if consecutive_failures >= 2:
                restart_gateway()

            if consecutive_failures >= max_failures_before_escalate:
                logging.critical(f"Failed to restore gateway after {max_failures_before_escalate} attempts")

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
```

### 2.3 方案 C：Windows 任务计划 + 自动重启

无需脚本，纯系统级方案。

**创建任务计划**：

1. 打开 `taskschd.msc`
2. 创建任务 → 触发器：系统启动
3. 操作：启动 `openclaw`，参数 `gateway start`
4. 设置 → 如果任务失败，每隔 1 分钟重启一次
5. 设置 → 允许最长运行时间：无限制

**注册表自动重启**：

```reg
Windows Registry Editor Version 5.00

[HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Run]
"OpenClawGateway"="cmd /c \"openclaw gateway start\""
```

---

## 3. 内存监控与预警

### 3.1 内存阈值告警

```python
# memory_watch.py
import psutil
import logging

GATEWAY_NAME = "openclaw"
MEMORY_LIMIT_MB = 1024  # 超过此值触发告警

proc = None
for p in psutil.process_iter(["pid", "name", "memory_info"]):
    if GATEWAY_NAME in p.info["name"]:
        proc = p
        break

if proc:
    mem_mb = proc.memory_info().rss / 1024 / 1024
    if mem_mb > MEMORY_LIMIT_MB:
        logging.warning(f"Gateway memory: {mem_mb:.0f}MB (limit: {MEMORY_LIMIT_MB}MB)")
```

### 3.2 自动内存清理

```python
# 当内存超限时重启网关
if mem_mb > MEMORY_LIMIT_MB * 1.5:
    logging.critical(f"Memory critical ({mem_mb:.0f}MB), restarting...")
    subprocess.run(["openclaw", "gateway", "restart"], timeout=30)
```

---

## 4. 日志轮转

### 4.1 日志文件管理

```bash
# 日志目录结构
~/.openclaw/logs/
├── gateway.log            # 当前日志
├── gateway.1.log          # 轮转备份
├── gateway.2.log
├── watchdog.log           # 守护脚本日志
└── crash/                 # 崩溃转储
    ├── 2026-04-01_143022.dump
    └── 2026-04-02_091512.dump
```

### 4.2 自动轮转脚本

```bash
#!/bin/bash
# 每天零时执行：日志轮转 + 清理 7 天前的日志

# 轮转
mv ~/.openclaw/logs/gateway.log ~/.openclaw/logs/gateway.$(date +%F).log

# 截断旧日志
find ~/.openclaw/logs -name "gateway.*.log" -mtime +7 -delete

# 保留最近 100MB 日志
du -sh ~/.openclaw/logs/
```

---

## 5. 故障排查速查表

| 现象 | 可能原因 | 排查命令 |
|------|----------|----------|
| 无法连接网关 | 进程未启动 | `netstat -ano \| findstr :18789` |
| 端口冲突 | 其他进程占用 | `netstat -ano \| findstr :18789` |
| 连接超时 | 防火墙/代理 | `Test-NetConnection 127.0.0.1 -Port 18789` |
| 响应缓慢 | 内存不足 | `tasklist \| findstr openclaw` 查看内存 |
| API 调用失败 | 网络不通 | `curl http://127.0.0.1:18789/health` |
| 配置不生效 | 未重启网关 | `openclaw gateway restart` |

---

## 6. 启动时自检清单

每次启动或重启后，建议执行以下快速自检：

```
1. 端口 18789 是否在监听？          □
2. /health 端点是否返回 200？       □
3. 子任务能否正常执行？             □
4. 记忆搜索是否正常？               □
5. 外部 API (如股票数据) 是否可达？  □
```

---

## 7. 推荐部署组合

| 环境 | 推荐方案 |
|------|----------|
| Windows 桌面 | 方案 B (Python 守护) + Windows 任务计划 |
| Linux 服务器 | Systemd 服务 + 方案 B |
| Docker 容器 | Docker restart policy: always |
| 开发/测试 | 仅网关自带看门狗，不额外部署 |

---

*通用保障方案，本文档不包含任何 API Key、Token 或私密配置。*
