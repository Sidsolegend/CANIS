"""
test_firmware_play.py - in PLAY the robot must keep asking the Pi whether Shifu is in view.

pollCommand() skips while a motion leg runs, so a roam that starts each leg in the same loop pass that ended the
last one would never poll again, and would drive on without ever seeing the dog. This compiles the REAL functions out
of CANIS_Core.ino against a small fake clock/HTTP layer and runs the loop order from loop(). Needs a host C++ compiler.
"""

import os
import re
import shutil
import subprocess

import pytest

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_CXX = shutil.which("c++") or shutil.which("g++")

_STUBS = r'''
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cctype>
#include <string>
#include "canis_config.h"
#undef CANIS_MOBILE_ENABLED
#define CANIS_MOBILE_ENABLED 0   // the word-command drive is what this test covers
unsigned long clockMs = 0;
unsigned long millis() { return clockMs; }
struct Port {
  template <class T> void print(T) {} template <class T> void println(T) {}
  template <class... A> void printf(const char*, A...) {}
} Serial, Serial2;
struct String : std::string {
  String(const char* s = "") : std::string(s) {}
  void trim() {} float toFloat() { return atof(c_str()); }
};
#define WL_CONNECTED 3
struct { int status() { return WL_CONNECTED; } } WiFi;
bool dogInView = false; int polls = 0, httpCode = 200;
struct HTTPClient {
  void begin(const char*) {} void setTimeout(int) {} void end() {}
  void collectHeaders(const char**, int) {} bool hasHeader(const char*) { return false; }
  String header(const char*) { return ""; }
  int GET() { polls++; return httpCode; }
  String getString() { return dogInView ? "kitchen-center" : "NONE"; }
};
const char *CANIS_TOKEN = "", *PI_HOST = "pi"; const int PI_PORT = 5000;
int robotMode = CANIS_MODE_PLAY, motionPhase = 0, rewards = 0;
bool patrolMode = false, visionActive = false, quietSeqSynced = false, usFault[3] = {false, false, false};
float usCm[3] = {-1, -1, -1};
char moveCmd[12] = "", visionZone[24] = "";
unsigned long lastEngageEnd = 0, lastRewardMs = 0, bootTime = 0, moveUntil = 0, lastMovePulse = 0,
              postBackoffUntil = 0, lastPoll = 0, lastReport = 0, lastVisionRefresh = 0, quietSeq = 0;
void reward(const char*) { rewards++; lastRewardMs = millis(); }
'''

_MAIN = r'''
int legs = 0;
void run(unsigned long ms) {
  for (unsigned long end = clockMs + ms; clockMs < end; clockMs += 20) {
    unsigned long now = clockMs, before = moveUntil;
    pollCommand(now); serviceMotion(now); serviceRoam(now);
    if (moveCmd[0] && moveUntil != before) legs++;
  }
}
int main() {
  run(CANIS_WARMUP_MS + 5000);
  polls = 0; legs = 0; run(10000);
  printf("roaming: legs=%d polls=%d\n", legs, polls);
  if (legs < 8 || polls < 5) return 1;
  dogInView = true; run(2500);
  printf("dog in view: rewards=%d move=%s\n", rewards, moveCmd);
  if (rewards != 1 || patrolMode || !strcmp(moveCmd, "FORWARD")) return 2;
  dogInView = false; httpCode = -1; run(10000);
  legs = 0; run(10000);
  printf("Pi down: legs=%d\n", legs);
  return legs < 8 ? 3 : 0;
}
'''


@pytest.mark.skipif(_CXX is None, reason="no host C++ compiler")
def test_play_keeps_looking_for_the_dog(tmp_path):
    with open(os.path.join(_REPO, "CANIS_Core", "CANIS_Core.ino"), encoding="utf-8") as f:
        ino = f.read()

    def function(signature):
        return re.search(r"^%s\(.*?^}$" % re.escape(signature), ino, re.M | re.S).group(0)

    parts = [function(s) for s in (
        "bool labelHas", "const char* zoneToDir", "const char* fleeDir", "void startMotion", "void stopMotion",
        "void serviceMotion", "void pollCommand", "void serviceRoam")]
    src, exe = tmp_path / "play.cpp", tmp_path / "play"
    src.write_text(_STUBS + "\n".join(parts) + _MAIN, encoding="utf-8")
    subprocess.run([_CXX, "-std=c++17", "-w", "-I", _REPO, str(src), "-o", str(exe)], check=True, timeout=60)
    p = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
    assert p.returncode == 0, p.stdout
