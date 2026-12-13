# SPDX-License-Identifier: MIT
"""Send a compact signed MCUboot image over the FRDM-MCXN236 J11 USBX port."""
import argparse
import struct
import time
import zlib
from pathlib import Path

import serial
from serial.tools.list_ports import comports


def find_port(requested=None):
    devices = [p.device for p in comports() if (p.vid, p.pid) == (0xCAFE, 0x2336)]
    if requested:
        devices = [p for p in devices if p == requested]
    if len(devices) != 1:
        raise RuntimeError("expected one J11 USBX device, specify --port if needed")
    return devices[0]


def info(port):
    port.write(b"INFO" + bytes(12))
    return port.readline().decode("ascii").strip()


def transfer(port, image):
    size = len(image)
    if not 1024 < size <= 0x1e000 or image[:4] != bytes.fromhex("3db8f396"):
        raise ValueError("expected a compact signed MCUboot image")
    header = struct.pack("<4sIII", b"SXU1", size, zlib.crc32(image), size ^ 0xffffffff)
    port.write(header)
    if port.readline() != b"READY\n":
        raise RuntimeError("device not ready for download")
    for offset in range(0, size, 512):
        block = image[offset:offset + 512]
        port.write(block)
        response = port.readline()
        expected = b"REBOOT\n" if offset + len(block) == size else b"OK\n"
        if response != expected:
            raise RuntimeError(f"offset {offset}: expected {expected!r}, got {response!r}")
    print(f"Staged {size} bytes. Waiting for MCUboot verification.", flush=True)


def wait_confirmed(requested, expected, trial):
    saw_trial = False
    deadline = time.monotonic() + 18
    time.sleep(1)
    last = ""
    while time.monotonic() < deadline:
        try:
            name = find_port(requested)
            with serial.Serial(name, 115200, timeout=1, write_timeout=1) as port:
                state = info(port)
            if state and state != last:
                print(state, flush=True)
                last = state
            if trial and state.startswith(trial + " "):
                saw_trial = True
            if state.endswith(" confirmed"):
                if trial and not saw_trial:
                    raise ValueError("old image retained but trial execution was not observed")
                if state.split()[0] != expected:
                    raise ValueError(f"expected {expected}, device retained {state}")
                return
        except (serial.SerialException, RuntimeError):
            pass  # J11 disappears during MCU reset.
        time.sleep(.4)
    raise RuntimeError(f"no confirmation, last state {last!r}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, nargs="?", help="omit to query the running version")
    parser.add_argument("--port")
    outcome = parser.add_mutually_exclusive_group()
    outcome.add_argument("--expect-revert", action="store_true",
                         help="require trial execution followed by rollback")
    outcome.add_argument("--expect-reject", action="store_true",
                         help="expect original version after failed validation")
    args = parser.parse_args()
    with serial.Serial(find_port(args.port), 115200, timeout=4, write_timeout=4) as port:
        current = info(port)
        print(f"{port.port} {current}", flush=True)
        if args.image is None:
            return
        if not current.endswith(" confirmed"):
            raise RuntimeError("running image has not confirmed yet")
        image = args.image.read_bytes()
        version = ".".join(map(str, struct.unpack_from("<BBH", image, 20)))
        transfer(port, image)
    previous = args.expect_revert or args.expect_reject
    wait_confirmed(args.port, current.split()[0] if previous else version,
                   version if args.expect_revert else None)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, struct.error) as exc:
        raise SystemExit(str(exc))
