#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 GitHub API 创建仓库并上传文件"""
import urllib.request
import json
import base64
import os

# 读取 GitHub token（从 Windows 凭据管理器）
import ctypes
from ctypes import wintypes

CRED_TYPE_GENERIC = 1

class CREDENTIAL(ctypes.Structure):
    _fields_ = [
        ('Flags', ctypes.c_ulong),
        ('Type', ctypes.c_ulong),
        ('TargetName', ctypes.c_wchar_p),
        ('Comment', ctypes.c_wchar_p),
        ('LastWritten', ctypes.c_longlong),
        ('CredentialBlobSize', ctypes.c_ulong),
        ('CredentialBlob', ctypes.c_void_p),
        ('Persist', ctypes.c_ulong),
        ('AttributeCount', ctypes.c_ulong),
        ('Attributes', ctypes.c_void_p),
        ('TargetAlias', ctypes.c_wchar_p),
        ('UserName', ctypes.c_wchar_p),
    ]

CredRead = ctypes.windll.advapi32.CredReadW
CredFree = ctypes.windll.advapi32.CredFree

def get_token():
    target = 'GitHub - https://api.github.com/ShangLing1987'
    ptr = ctypes.c_void_p()
    result = CredRead(target, CRED_TYPE_GENERIC, 0, ctypes.byref(ptr))
    if not result:
        return None
    cred = ctypes.cast(ptr, ctypes.POINTER(CREDENTIAL)).contents
    blob_data = (ctypes.c_char * cred.CredentialBlobSize)()
    ctypes.memmove(blob_data, cred.CredentialBlob, cred.CredentialBlobSize)
    token = blob_data.raw.decode('utf-16-le').strip('\x00').strip()
    CredFree(ptr)
    return token

def api_call(method, path, data=None, token=None):
    url = f'https://api.github.com{path}'
    headers = {
        'User-Agent': 'ShanLing/1.0',
        'Content-Type': 'application/json',
        'Accept': 'application/vnd.github.v3+json',
    }
    if token:
        headers['Authorization'] = f'token {token}'
    
    body = json.dumps(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    
    try:
        resp = urllib.request.urlopen(req, timeout=30)
        return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f'   HTTP {e.code}: {e.read().decode()[:200]}')
        return None

def main():
    token = get_token()
    
    if token and len(token) > 20:
        print(f'Token found: {token[:8]}... (len={len(token)})')
    else:
        print('Token not found or too short. Trying without auth...')
        token = None
    
    # 1. 创建仓库
    print('\n1. Creating repository...')
    repo = api_call('POST', '/user/repos', {
        'name': 'openclaw-sysguard',
        'description': 'OpenClaw 系统健康巡检与优化工具集',
        'private': False,
        'auto_init': False,
    }, token)
    
    if not repo:
        # 可能已存在
        print('1b. Checking if repo already exists...')
        repo = api_call('GET', '/repos/ShangLing1987/openclaw-sysguard', token=token)
    
    if not repo:
        print('Cannot create or find repo. Aborting.')
        return
    
    clone_url = repo.get('clone_url', '')
    html_url = repo.get('html_url', '')
    print(f'   Repo: {html_url}')
    
    # 2. 上传文件
    print('\n2. Uploading files...')
    files_dir = os.path.expanduser(r'~\.openclaw\workspace\opensource')
    
    files_to_upload = [
        'sysguard.py',
        'sysguard.ps1',
        'README.md',
        'openclaw_optimization_guide.md',
        'gateway_stability_setup.md',
    ]
    
    # 第一次 commit 需要先创建初始文件
    # 用 git 树 API 一次提交所有文件
    for filename in files_to_upload:
        filepath = os.path.join(files_dir, filename)
        if not os.path.exists(filepath):
            print(f'   SKIP {filename} (not found)')
            continue
        
        with open(filepath, 'rb') as f:
            content = f.read()
        
        content_b64 = base64.b64encode(content).decode()
        
        print(f'   Uploading {filename} ({len(content)} bytes)...')
        result = api_call('PUT', f'/repos/ShangLing1987/openclaw-sysguard/contents/{filename}', {
            'message': f'Add {filename}',
            'content': content_b64,
        }, token)
        
        if result:
            print(f'      OK')
        else:
            print(f'      FAILED')
    
    print(f'\nDone! Visit: {html_url}')

if __name__ == '__main__':
    main()
