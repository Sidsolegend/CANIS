"""Run each module's built-in --selftest, so CI also covers the safety filter, estimator and vision geometry."""

import os
import subprocess
import sys

import pytest

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


@pytest.mark.parametrize("script", [
    "control/motion_controller.py",
    "vision/detect_yolo.py",
    "vision/detect_fixed.py",
    "audio/detect_bark.py",
])
def test_selftest_passes(script):
    p = subprocess.run([sys.executable, os.path.join(_REPO, script), "--selftest"],
                       capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
