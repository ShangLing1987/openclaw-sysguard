# OpenClaw SysGuard

通用 OpenClaw 系统健康巡检与优化工具集。

## 概况

SysGuard 是为 OpenClaw 代理平台设计的一站式运维工具包，提供：

- **系统健康巡检** — 快速检查工作空间、网关状态、API 可达性、Git 状态
- **网关稳定性保障** — 守护脚本与自愈方案
- **配置优化指南** — 性能、安全、成本优化参考

## 快速开始

### 系统巡检

```bash
# Python 版本 (跨平台)
python3 sysguard.py

# PowerShell 版本 (Windows)
powershell -ExecutionPolicy Bypass -File sysguard.ps1
```

输出示例：

```
==================================================
  系统健康巡检
  2026-05-01 12:00:00
==================================================

[检查] 工作空间
----------------------------------------
  [OK] 文件总数: 807
  [OK] 总大小:   19.4MB

[检查] 网关进程 (端口 18789)
----------------------------------------
  [OK] 网关响应正常 (HTTP 200)

[检查] 腾讯财经API
----------------------------------------
  [OK] 贵州茅台 (sh600519): 当前 1384.79  涨跌 -1.17%

[摘要]
  健康评分: 100/100
  系统运行良好。
```

### 网关守护

```bash
# Python 守护脚本
python3 gateway_watchdog.py

# 后台运行 (Linux)
nohup python3 gateway_watchdog.py > ~/.openclaw/logs/watchdog.log 2>&1 &
```

## 文件清单

| 文件 | 用途 |
|------|------|
| `sysguard.py` | Python 通用巡检脚本 |
| `sysguard.ps1` | PowerShell 通用巡检脚本 |
| `openclaw_optimization_guide.md` | 配置优化指南 |
| `gateway_stability_setup.md` | 网关稳定性保障方案 |

## 项目结构

```
opensource/
├── sysguard.py                         # 巡检脚本 (Python)
├── sysguard.ps1                        # 巡检脚本 (PowerShell)
├── openclaw_optimization_guide.md      # 配置优化指南
├── gateway_stability_setup.md          # 网关保障方案
└── README.md                           # 项目主页 (本文件)
```

## 依赖

- **sysguard.py**: Python 3.6+ (标准库即可，无第三方依赖)
- **sysguard.ps1**: PowerShell 5.1+ (Windows)
- **gateway 守护**: Python 3.6+ 或 PowerShell 5.1+

## 许可证

MIT License

---

*由 OpenClaw SysGuard 自动生成 — 通用运维工具集，不包含任何私密配置。*
