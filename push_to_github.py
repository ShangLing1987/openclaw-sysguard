#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""尝试通过 GitHub API 创建仓库并推送"""
import urllib.request
import json
import os
import subprocess

# 检查是否有 GH_TOKEN
token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
if not token:
    # 检查 .env 文件
    env_file = os.path.expanduser("~/.openclaw/.env")
    if os.path.exists(env_file):
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if "GITHUB" in line or "GIT" in line:
                    parts = line.split("=", 1)
                    if len(parts) == 2:
                        val = parts[1].strip().strip("\"'")
                        if val:
                            token = val
                            break

if token:
    print("找到 token，正在创建仓库...")
    req = urllib.request.Request(
        "https://api.github.com/user/repos",
        data=json.dumps({
            "name": "openclaw-sysguard",
            "description": "OpenClaw 系统健康巡检与优化工具集",
            "private": False,
            "auto_init": False
        }).encode(),
        headers={
            "User-Agent": "ShanLing/1.0",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github.v3+json",
            "Authorization": f"token {token}"
        },
        method="POST"
    )
    try:
        resp = urllib.request.urlopen(req)
        data = json.loads(resp.read())
        print(f"仓库创建成功: {data['html_url']}")
        
        # 推送本地仓库
        os.chdir(os.path.expanduser("~/.openclaw/workspace/opensource"))
        subprocess.run(["git", "remote", "add", "origin", data["clone_url"]], check=True)
        subprocess.run(["git", "push", "-u", "origin", "master"], check=True)
        print("推送成功！")
    except urllib.error.HTTPError as e:
        body = json.loads(e.read())
        msg = body.get("message", "unknown")
        print(f"创建失败: {e.code} - {msg}")
else:
    print("没有找到 GitHub Token")
    print("")
    print("请山猫在 GitHub 生成 Personal Access Token：")
    print("1. 打开 https://github.com/settings/tokens")
    print("2. Generate new token (classic)")
    print("3. 勾选 repo 和 gist 权限")
    print("4. 生成后添加到环境变量:")
    print("   setx GH_TOKEN your_token_here")
    print("   或写入 ~/.openclaw/.env: GH_TOKEN=your_token_here")
    print("")
    print("或者直接用 GitHub Desktop：")
    print("1. 打开 GitHub Desktop 登录")
    print("2. File > Add Local Repository")
    print("3. 选择: C:/Users/1/.openclaw/workspace/opensource/")
    print("4. Publish repository")
    print("5. 取名 openclaw-sysguard")
