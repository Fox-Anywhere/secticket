import sys
import os
import json
import subprocess
import tempfile
import urllib.request

from version import __version__, GITHUB_REPO

_API_URL = f'https://api.github.com/repos/{GITHUB_REPO}/releases/latest'


def _version_gt(a, b):
    try:
        return tuple(int(x) for x in a.split('.')) > tuple(int(x) for x in b.split('.'))
    except ValueError:
        return False


def check_update():
    """
    Queries GitHub Releases API for a newer version.
    Returns (new_version_str, exe_download_url) or (None, None).
    Never raises — returns (None, None) on any error including offline.
    """
    try:
        req = urllib.request.Request(
            _API_URL,
            headers={'User-Agent': f'SecTicket/{__version__}'},
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            data = json.loads(r.read().decode())

        tag = data.get('tag_name', '').lstrip('v')
        if not tag or not _version_gt(tag, __version__):
            return None, None

        for asset in data.get('assets', []):
            if asset.get('name', '').lower().endswith('.exe'):
                return tag, asset['browser_download_url']

        return None, None
    except Exception:
        return None, None


def download_and_apply(download_url):
    """
    Downloads the new exe, writes a batch script that replaces the current
    exe while it is closed, then relaunches it.
    Calls sys.exit(0) to release the file lock on the current exe.
    Never raises — on any error returns False so the caller can continue.
    """
    try:
        current_exe = sys.executable
        tmp_dir = tempfile.mkdtemp(prefix='SecTicket_update_')
        new_exe  = os.path.join(tmp_dir, 'SecTicket.exe')
        bat_path = os.path.join(tmp_dir, 'update.bat')

        urllib.request.urlretrieve(download_url, new_exe)

        bat_lines = [
            '@echo off',
            'timeout /t 2 /nobreak >nul',
            f'copy /y "{new_exe}" "{current_exe}"',
            f'start "" "{current_exe}"',
            'del "%~f0"',
        ]
        with open(bat_path, 'w', encoding='cp1252') as f:
            f.write('\r\n'.join(bat_lines) + '\r\n')

        subprocess.Popen(
            ['cmd', '/c', bat_path],
            creationflags=subprocess.CREATE_NO_WINDOW,
            close_fds=True,
        )
        sys.exit(0)
    except Exception:
        return False
