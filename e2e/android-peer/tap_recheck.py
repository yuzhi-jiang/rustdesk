"""Check that ordinary touch taps do not produce a CANCEL/second DOWN on the fixed receiver."""

from contextlib import ExitStack
import json
import sys
import time

import ime
import peer_device as peer
import run
from cases import Comparison, DOWN, UP, broadcast, frame
from compare_peers import SETTLE_SECONDS, calibration, connect

VERSION = "1.5.5"
CONTROLLER_API = 34
POINT = (480, 720)
TAPS = 8


def measure(sequence):
    if not peer.target_focused():
        raise AssertionError("Receiver target not focused")
    before = peer.events()
    if broadcast("/".join(sequence)) != "dispatched":
        raise AssertionError("Controller failed to dispatch tap")
    time.sleep(SETTLE_SECONDS)
    after = peer.events()
    if after[:len(before)] != before:
        raise AssertionError("Receiver event buffer lost")
    return after[len(before):]


def compare(resources):
    peer.prepare_receiver(VERSION)
    calibration()
    peer.shell("am", "start", "-W", "-n", ime.APP + "/.MainActivity")
    port = peer.share(VERSION)
    suite = Comparison("15650", CONTROLLER_API, ime.DENSITY)
    suite.label = "master"
    run.setup_device(resources, suite)
    run.start_app(resources, suite, "Y")
    connect(port)
    failures = []
    for i in range(TAPS):
        events = measure([frame("touch", DOWN, POINT), frame("touch", UP, POINT)])
        actions = [v.split()[0] for v in events]
        ok = actions == ["DOWN", "UP", "CLICK"]
        print(json.dumps({"tap": i + 1, "result": "PASS" if ok else "FAIL", "events": events}), flush=True)
        if not ok:
            failures.append(f"tap {i + 1}: {events}")
    if failures:
        raise AssertionError("; ".join(failures))


if __name__ == "__main__":
    print(f"::add-mask::{ime.PASSWORD}", flush=True)
    with ExitStack() as resources:
        peer.boot(resources)
        try:
            compare(resources)
        except (AssertionError, RuntimeError):
            print("Receiver controls", list(peer.labels()), flush=True)
            print("Listening", peer.listening(), "Target focused", peer.target_focused(), flush=True)
            raise
