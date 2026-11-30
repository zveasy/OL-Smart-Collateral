"""CI boundary checks; no source application logic changed."""
import importlib.util
import os
from pathlib import Path
import socket
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('qualification_runner', ROOT/'scripts/ci/run_lifecycle_qualification.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

class LifecycleCIQualificationTests(unittest.TestCase):
    def test_missing_consumer_fails_before_tests(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError): runner.preflight()

    def test_wrong_pin_denied(self):
        with patch.dict(os.environ, {'OMNIS_CAPITAL_ROOT': str(ROOT)}, clear=True):
            with patch.object(runner.subprocess, 'check_output', return_value='a'*40):
                with self.assertRaises(RuntimeError): runner.preflight()

    def test_external_socket_denied(self):
        original = (socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo)
        try:
            runner.block_external_sockets()
            with socket.socket() as connection:
                with self.assertRaises(PermissionError): connection.connect(('192.0.2.1', 443))
                with self.assertRaises(PermissionError): connection.connect_ex(('192.0.2.1', 443))
            with self.assertRaises(PermissionError): socket.getaddrinfo('outside.invalid', 443)
        finally:
            socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo = original

    def test_checkout_pin_is_fixed(self):
        self.assertEqual(runner.CAPITAL_PIN, '827b4957ea9ff5ea3d88566600d1afa7a8ef1e4b')

    def test_nested_consumer_not_collected(self):
        import subprocess
        import sys
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path/'tests').mkdir()
            (path/'tests/test_owned.py').write_text('def test_owned(): pass\n')
            nested = path/'_ci/capital-baseline/tests'
            nested.mkdir(parents=True)
            (nested/'test_not_owned.py').write_text('raise RuntimeError("Nested consumer collected")\n')
            result = subprocess.run([sys.executable, '-m', 'pytest', '--collect-only', *runner.PYTEST_TARGETS], cwd=path, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertIn('test_owned', result.stdout)
            self.assertNotIn('test_not_owned', result.stdout)
