"""Fail-closed local/CI qualification; no live provider opt-ins."""
import ipaddress
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import unittest

CAPITAL_PIN = '827b4957ea9ff5ea3d88566600d1afa7a8ef1e4b'
ROOT = Path(__file__).resolve().parents[2]
PYTEST_TARGETS = ['-q', 'tests']

def preflight():
    root = os.environ.get('OMNIS_CAPITAL_ROOT') or os.environ.get('OMNIS_CAPITAL_CHECKOUT')
    if not root:
        raise RuntimeError('Exact legacy Capital checkout is required; skips are not qualification')
    path = Path(root).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(['git', '-C', str(path), *args], text=True, stderr=subprocess.PIPE).strip()
    if Path(git('rev-parse', '--show-toplevel')).resolve() != path:
        raise RuntimeError('Consumer path must be a checkout root')
    if git('rev-parse', 'HEAD') != CAPITAL_PIN:
        raise RuntimeError('Wrong legacy Capital revision')
    if git('remote', 'get-url', 'origin') not in ('https://github.com/zveasy/OMNIS-Capital.git', 'https://github.com/zveasy/OMNIS-Capital'):
        raise RuntimeError('Wrong legacy Capital repository owner/destination')
    if git('status', '--porcelain', '--untracked-files=normal'):
        raise RuntimeError('Legacy Capital checkout must be clean')
    for name, value in os.environ.items():
        if name.startswith('VEIL_') and ('LIVE' in name or 'SANDBOX_SMOKE' in name) and value.lower() in ('1', 'true', 'yes'):
            raise RuntimeError('Live provider opt-in is forbidden: ' + name)
    return path


def block_external_sockets():
    original_connect = socket.socket.connect
    original_connect_ex = socket.socket.connect_ex
    original_resolve = socket.getaddrinfo
    def local_host(host):
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return host == 'localhost'
    def check(sock, address):
        if sock.family in (socket.AF_INET, socket.AF_INET6) and not local_host(address[0]):
            raise PermissionError('External network disabled during synthetic CI tests')
    def guarded(sock, address):
        check(sock, address)
        return original_connect(sock, address)
    def guarded_ex(sock, address):
        check(sock, address)
        return original_connect_ex(sock, address)
    def resolve(host, *args, **kwargs):
        if host is not None and not local_host(host):
            raise PermissionError('External DNS disabled during synthetic CI tests')
        return original_resolve(host, *args, **kwargs)
    socket.socket.connect = guarded
    socket.socket.connect_ex = guarded_ex
    socket.getaddrinfo = resolve


ALLOWED_SKIPS = {}


def main():
    preflight()
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / 'src'))
    block_external_sockets()
    import pytest
    class SkipGate:
        def __init__(self): self.skipped = []
        def pytest_runtest_logreport(self, report):
            if report.skipped: self.skipped.append(report.nodeid)
        def pytest_collectreport(self, report):
            if report.skipped: self.skipped.append(report.nodeid)
    gate = SkipGate()
    status = pytest.main(PYTEST_TARGETS, plugins=[gate])
    print(json.dumps({'unexpected_skips': gate.skipped, 'network_policy': 'loopback-only'}))
    if status or gate.skipped: raise SystemExit(1)

if __name__ == '__main__':
    main()
