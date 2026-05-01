#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sysguard.py — 通用系统健康巡检脚本

Usage:  python3 sysguard.py

Standalone script to check:
  - Workspace file count and size
  - Gateway process (port 18789)
  - Git repository status
  - Tencent Finance API (demo: sh600519 贵州茅台)

No third-party dependencies required.
"""

import os
import sys
import subprocess
import platform
import datetime
import urllib.request
import ssl


def get_size_str(size_bytes):
    """Format bytes to human-readable size string."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f}{unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f}TB"


def check_workspace(workspace_path=None):
    """
    Check workspace file count, total size, and top file types.

    Args:
        workspace_path: Path to the workspace directory.
                        Defaults to the parent directory of this script.

    Returns:
        True if checkpoint completed, False on critical failure.
    """
    print("\n[检查] 工作空间")
    print("-" * 40)

    if workspace_path is None:
        workspace_path = os.path.dirname(os.path.abspath(__file__))

    try:
        total_files = 0
        total_size = 0
        file_types = {}
        for root, dirs, files in os.walk(workspace_path):
            # Skip .git and archive directories
            skip_dirs = {".git", "archive", "node_modules", "__pycache__",
                         ".venv", "venv", "env", "dist", "build"}
            dirs[:] = [d for d in dirs if d not in skip_dirs]

            for f in files:
                fp = os.path.join(root, f)
                try:
                    sz = os.path.getsize(fp)
                    total_files += 1
                    total_size += sz
                    ext = os.path.splitext(f)[1].lower() or "(no ext)"
                    file_types[ext] = file_types.get(ext, 0) + 1
                except OSError:
                    pass

        print(f"  [OK] 文件总数: {total_files}")
        print(f"  [OK] 总大小:   {get_size_str(total_size)}")
        print(f"  文件类型 Top 5:")
        for ext, cnt in sorted(file_types.items(), key=lambda x: -x[1])[:5]:
            print(f"    {ext:<12} {cnt} 个")
        return True
    except Exception as e:
        print(f"  [FAIL] 工作空间检查异常: {e}")
        return False


def check_gateway(port=18789):
    """
    Check if the gateway process is running on the specified port.

    Detection methods (in order):
      1. netstat / ss to find process listening on port
      2. HTTP health check at http://127.0.0.1:<port>/health
      3. Check running Node.js processes

    Args:
        port: Port number to check (default: 18789).

    Returns:
        True if gateway appears running, False otherwise, None if undetermined.
    """
    print(f"\n[检查] 网关进程 (端口 {port})")
    print("-" * 40)

    try:
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        conn.request("GET", "/health")
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")[:200]
        print(f"  [OK] 网关响应正常 (HTTP {resp.status})")
        if body:
            print(f"       响应: {body}")
        conn.close()
        return True
    except Exception:
        pass

    try:
        if platform.system() == "Windows":
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True, text=False, timeout=5
            )
            _raw = result.stdout.decode("utf-8", errors="replace")
            for line in _raw.split("\n"):
                if "LISTENING" in line and f":{port}" in line:
                    parts = line.strip().split()
                    pid = parts[-1]
                    print(f"  [OK] 进程监听中 (PID {pid}, 端口 {port})")
                    return True
        else:
            result = subprocess.run(
                ["ss", "-tlnp"],
                capture_output=True, text=False, timeout=5
            )
            _raw = result.stdout.decode("utf-8", errors="replace")
            for line in _raw.split("\n"):
                if f":{port}" in line:
                    print(f"  [OK] 进程监听中 (端口 {port})")
                    return True
    except Exception:
        pass

    try:
        proc_name = "node.exe" if platform.system() == "Windows" else "node"
        result = subprocess.run(
            ["tasklist" if platform.system() == "Windows"
             else "pgrep", "-a" if platform.system() == "Windows" else "",
             proc_name if platform.system() == "Windows" else "."],
            capture_output=True, text=True, timeout=5,
            shell=(platform.system() != "Windows")
        )
        lines = [l.strip() for l in result.stdout.split("\n")
                 if l.strip() and proc_name.split(".")[0] in l.lower()]
        if lines:
            print(f"  [OK] {proc_name} 进程运行中 ({len(lines)} 个)")
            return True
    except Exception:
        pass

    print(f"  [WARN] 未发现监听端口 {port} 的进程")
    print("  [WARN] 网关可能未运行！建议检查")
    return False


def check_tencent_api():
    """
    Test the Tencent Finance API with demo stock sh600519 (贵州茅台).

    Returns:
        True if all API calls succeed, False otherwise.
    """
    print("\n[检查] 腾讯财经API (示例: sh600519 贵州茅台)")
    print("-" * 40)

    symbols = [
        ("sh600519", "贵州茅台"),
    ]

    success = 0
    fail = 0

    for code, name in symbols:
        try:
            url = f"https://qt.gtimg.cn/q={code}"
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120 Safari/537.36",
            })
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

            resp = urllib.request.urlopen(req, timeout=10, context=context)
            raw = resp.read().decode("gbk")
            parts = raw.split("~")

            if len(parts) > 35:
                price = parts[3]
                change = parts[32]
                high = parts[33]
                low = parts[34]
                print(f"  [OK] {name} ({code}): 当前 {price}  涨跌 {change}%  "
                      f"高 {high}  低 {low}")
                success += 1
            else:
                print(f"  [OK] {name} ({code}): 数据可达")
                success += 1
        except Exception as e:
            err_msg = str(e)[:80]
            print(f"  [FAIL] {name} ({code}): {err_msg}")
            fail += 1

    total = success + fail
    if fail == 0:
        print(f"  [PASS] 全部 {success}/{total} API 测试通过")
    elif success > 0:
        print(f"  [WARN] 部分通过 ({success}/{total})")
    else:
        print(f"  [FAIL] 全部 {fail}/{total} API 测试失败")
    return fail == 0


def check_git_status(workspace_path=None):
    """
    Check Git repository status.

    Args:
        workspace_path: Path to the workspace directory.

    Returns:
        True if Git check passed, False otherwise.
    """
    print("\n[检查] Git仓库")
    print("-" * 40)

    if workspace_path is None:
        workspace_path = os.path.dirname(os.path.abspath(__file__))

    try:
        # Check if we are inside a Git repo
        result = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            capture_output=True, text=True, timeout=5,
            cwd=workspace_path
        )
        if result.returncode != 0:
            print("  [FAIL] 不是Git仓库")
            return False

        def _git_run(*args):
            r = subprocess.run(
                ["git"] + list(args),
                capture_output=True, text=False, timeout=5,
                cwd=workspace_path
            )
            return (r.stdout or b"").decode("utf-8", errors="replace").strip()

        branch = _git_run("rev-parse", "--abbrev-ref", "HEAD")
        last_commit = _git_run("log", "-1", "--format=%s (%ar)")
        status = _git_run("status", "--porcelain")

        dirty = bool(status)

        print(f"  [OK] 分支:     {branch}")
        print(f"  [OK] 最新提交: {last_commit}")
        if dirty:
            untracked = len([l for l in status.split("\n") if l.startswith("??")])
            modified = len([l for l in status.split("\n") if l.startswith(" M")])
            staged = len([l for l in status.split("\n") if l.startswith("M ")])
            print(f"  [WARN] 工作区:   有未提交更改")
            print(f"    未跟踪: {untracked}, 修改: {modified}, 暂存: {staged}")
        else:
            print(f"  [OK] 工作区:   干净")

        return True

    except Exception as e:
        print(f"  [WARN] Git检查失败: {e}")
        return False


def calculate_health_score(gateway_ok, api_ok, git_ok):
    """
    Calculate a health score based on check results.

    Args:
        gateway_ok: Gateway check result (True/False/None).
        api_ok: API check result (True/False).
        git_ok: Git check result (True/False).

    Returns:
        Integer score (0-100).
    """
    score = 100
    if not gateway_ok:
        score -= 30
    if not api_ok:
        score -= 25
    if not git_ok:
        score -= 15
    return max(0, score)


def print_summary(items, score, elapsed, gateway_ok, api_ok):
    """Print the health check summary section."""
    print("\n" + "=" * 50)
    print("  [摘要] 健康检查")
    print("=" * 50)

    for item in items:
        print(f"  {item}")

    print(f"\n  健康评分: {score}/100")
    print(f"  耗时:     {elapsed:.1f}秒")

    if score >= 90:
        print("\n  系统运行良好。")
    elif score >= 60:
        print("\n  系统基本正常，部分功能需关注。")
    else:
        print("\n  系统健康状况不佳，建议排查。")

    print("=" * 50)

    return score


def main():
    """Main entry point — run all checks and produce summary."""
    start_time = datetime.datetime.now()

    print("=" * 50)
    print("  系统健康巡检")
    print(f"  {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)

    # System info
    print("\n[检查] 系统信息")
    print("-" * 40)
    try:
        print(f"  [OK] 系统:     {platform.system()} {platform.release()} "
              f"({platform.machine()})")
        py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        print(f"  [OK] Python:   {py_ver}")
        print(f"  [OK] 时间:     {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    except Exception as e:
        print(f"  [WARN] 系统信息获取异常: {e}")

    # Run checks
    check_workspace()
    git_ok = check_git_status()
    gateway_ok = check_gateway()
    api_ok = check_tencent_api()

    # Build summary
    score = calculate_health_score(gateway_ok, api_ok, git_ok)
    elapsed = (datetime.datetime.now() - start_time).total_seconds()

    items = []
    if gateway_ok:
        items.append("[OK] 网关运行中")
    else:
        items.append("[WARN] 网关可能离线")
    if api_ok:
        items.append("[OK] 腾讯API正常")
    else:
        items.append("[FAIL] 腾讯API异常")
    if git_ok:
        items.append("[OK] Git仓库正常")
    else:
        items.append("[FAIL] Git仓库异常")

    print_summary(items, score, elapsed, gateway_ok, api_ok)

    sys.exit(0 if score >= 60 else 1)


if __name__ == "__main__":
    main()
