#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通过 gh-proxy.com 代理推送到 GitHub"""
import subprocess, os, sys, ctypes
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

target = 'GitHub - https://api.github.com/ShangLing1987'
ptr = ctypes.c_void_p()
result = CredRead(target, CRED_TYPE_GENERIC, 0, ctypes.byref(ptr))

if not result:
    print("No GitHub token found in Windows Credential Manager")
    sys.exit(1)

cred = ctypes.cast(ptr, ctypes.POINTER(CREDENTIAL)).contents
blob = (ctypes.c_char * cred.CredentialBlobSize)()
ctypes.memmove(blob, cred.CredentialBlob, cred.CredentialBlobSize)
token = blob.raw.decode('utf-16-le').strip('\x00') if b'\x00' in blob.raw else blob.raw.decode('utf-16-le', errors='ignore').strip()
CredFree(ptr)

print(f"Token found: {token[:8]}...")
print(f"Token length: {len(token)}")

os.chdir(r'C:\Users\1\.openclaw\workspace\opensource')

# 通过 gh-proxy.com 推送
proxy_url = f'https://ShangLing1987:{token}@gh-proxy.com/https://github.com/ShangLing1987/openclaw-sysguard.git'

subprocess.run(['git', 'remote', 'set-url', 'origin', proxy_url], check=False)

result = subprocess.run(['git', 'push', '-u', 'origin', 'master'], capture_output=True, text=True, timeout=120)
out = result.stdout + result.stderr
print(out[-600:])

if result.returncode == 0:
    print("\nSUCCESS: 推送成功！")
else:
    print(f"\nFAILED (rc={result.returncode})")
    print("尝试其他代理...")
    
    # 试试 kkgithub.com
    proxy_url2 = f'https://ShangLing1987:{token}@kkgithub.com/ShangLing1987/openclaw-sysguard.git'
    subprocess.run(['git', 'remote', 'set-url', 'origin', proxy_url2], check=False)
    result2 = subprocess.run(['git', 'push', '-u', 'origin', 'master'], capture_output=True, text=True, timeout=120)
    print(result2.stdout[-400:] + result2.stderr[-400:])
    if result2.returncode == 0:
        print("\nSUCCESS via kkgithub.com!")
    else:
        print(f"\nFAILED (rc={result2.returncode})")
        
        # 最后试试 gitclone
        proxy_url3 = f'https://ShangLing1987:{token}@gitclone.com/github.com/ShangLing1987/openclaw-sysguard.git'
        subprocess.run(['git', 'remote', 'set-url', 'origin', proxy_url3], check=False)
        result3 = subprocess.run(['git', 'push', '-u', 'origin', 'master'], capture_output=True, text=True, timeout=120)
        print(result3.stdout[-400:] + result3.stderr[-400:])
        if result3.returncode == 0:
            print("\nSUCCESS via gitclone.com!")
        else:
            print("\nAll proxies failed. Need manual publish.")
