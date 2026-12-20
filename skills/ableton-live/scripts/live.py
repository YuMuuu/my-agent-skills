"""Send one local AbletonOSC request and print the result as JSON."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import socket
import sys
import time


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("get", "send"))
    parser.add_argument("address", help="One /live/... address without wildcards")
    parser.add_argument("args", nargs="?", type=json.loads, default=[], help="JSON array")
    request = parser.parse_args()
    if not re.fullmatch(r"/live(?:/[a-zA-Z0-9_]+)+", request.address):
        parser.error("Specify one /live/... address without wildcards")
    query = request.address == "/live/test" or "/get/" in request.address
    if query != (request.mode == "get"):
        parser.error("Use get for queries and send for changes")
    if not isinstance(request.args, list) or any(
        not isinstance(arg, (int, float, str)) or arg == "*"
        or (isinstance(arg, float) and not math.isfinite(arg))
        for arg in request.args
    ):
        parser.error("Expected a flat JSON array of numbers, booleans or strings without '*'")
    return request


def main():
    request = parse_args()
    default = Path.home() / "Music/Ableton/User Library/Remote Scripts/AbletonOSC"
    sys.path.insert(0, os.environ.get("ABLETONOSC_DIR", str(default)))
    try:
        from pythonosc.osc_message import OscMessage
        from pythonosc.osc_message_builder import OscMessageBuilder
    except ModuleNotFoundError as error:
        raise SystemExit("Set ABLETONOSC_DIR to the AbletonOSC folder containing pythonosc") from error

    builder = OscMessageBuilder(address=request.address)
    for value in request.args:
        builder.add_arg(value)
    packet = builder.build().dgram
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("127.0.0.1", 11001))
        sock.connect(("127.0.0.1", 11000))
        sock.send(packet)
        # Setters usually have no reply. Allow a short window for /live/error.
        writing = request.mode == "send"
        deadline = time.monotonic() + (0.5 if writing else 3.0)
        while (remaining := deadline - time.monotonic()) > 0:
            sock.settimeout(remaining)
            try:
                message = OscMessage(sock.recv(65535))
            except socket.timeout:
                break
            if message.address == "/live/error":
                raise SystemExit(f"AbletonOSC: {message.params}")
            if message.address == request.address:
                return {"address": message.address, "args": message.params}
        if writing:
            return {"address": request.address, "status": "sent, verify with get"}
        raise SystemExit(f"No reply to {request.address} within 3 seconds")


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except OSError as error:
        sys.exit(f"Local AbletonOSC (UDP 11000/11001): {error}")
