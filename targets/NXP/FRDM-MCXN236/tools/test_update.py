# SPDX-License-Identifier: MIT
"""Exercise J11 failure recovery, starting on confirmed green and ending on blue."""
import argparse
import struct
import time
import zlib
from pathlib import Path

import serial
from pyocd.core.helpers import ConnectHelper

from update import find_port, info, transfer, wait_confirmed

GREEN = "1.0.0 green confirmed"
BLUE = "2.0.0 blue confirmed"


def require(actual, expected):
    if actual != expected:
        raise RuntimeError(f"expected {expected!r}, got {actual!r}")


def connect():
    return serial.Serial(find_port(), 115200, timeout=4, write_timeout=4)


def packet(port, data, expected):
    port.write(data)
    require(port.readline(), expected)


def header(data, crc_error=0):
    size = len(data)
    return struct.pack("<4sIII", b"SXU1", size, zlib.crc32(data) ^ crc_error, ~size & 0xffffffff)


def partial(port, data):
    packet(port, header(data), b"READY\n")
    for offset in range(0, 8192, 512):
        packet(port, data[offset:offset + 512], b"OK\n")


def check_bad_inputs(data):
    with connect() as port:
        require(info(port), GREEN)
        for size in (0, 1024, 0x1e001, 0xffffffff):
            packet(port, struct.pack("<4sIII", b"SXU1", size, 0, ~size & 0xffffffff), b"ERROR\n")
        packet(port, header(data)[:-1] + b"\0", b"ERROR\n")
        packet(port, header(data), b"READY\n")
        older = bytearray(data[:512])
        older[20:24] = bytes(4)
        packet(port, older, b"ERROR\n")
        packet(port, header(data, crc_error=1), b"READY\n")
        for offset in range(0, len(data), 512):
            last = offset + 512 >= len(data)
            packet(port, data[offset:offset + 512], b"ERROR\n" if last else b"OK\n")
        require(info(port), GREEN)
        partial(port, data)
    time.sleep(.2)
    with connect() as port:
        require(info(port), GREEN)
        partial(port, data)
        time.sleep(5.5)
        require(info(port), GREEN)
    print("PASS lengths, complement, older version, CRC, close/reopen and idle timeout")


def reset(probe):
    with ConnectHelper.session_with_chosen_probe(
        unique_id=probe, target_override="cortex_m", connect_mode="attach"
    ) as session:
        if "MCXN236" not in session.probe.product_name.upper():
            raise RuntimeError("expected the FRDM-MCXN236 probe")
        session.target.selected_core.reset()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True, help="on-board MCU-Link unique ID")
    parser.add_argument("--power-cut", action="store_true", help="pause for manual power cycle")
    args = parser.parse_args()
    data = Path("build/blue/blue.signed.bin").read_bytes()
    trial = Path("build/trial/trial.signed.bin").read_bytes()
    check_bad_inputs(data)
    with connect() as port:
        partial(port, data)
    if args.power_cut:
        input("Unplug both cables, wait for LEDs to go dark, reconnect, then press Enter. ")
    else:
        reset(args.probe)
    wait_confirmed(None, "1.0.0", None)
    print("PASS restart with partial image")

    # The transport CRC is valid for these altered bytes. MCUboot must reject them.
    for label, offset in (("signature", -1), ("payload", 0x800)):
        damaged = bytearray(data)
        damaged[offset] ^= 1
        with connect() as port:
            transfer(port, damaged)
        wait_confirmed(None, "1.0.0", None)
        print(f"PASS rejected altered {label}")

    with connect() as port:
        transfer(port, trial)
    wait_confirmed(None, "1.0.0", "1.1.0")
    print("PASS unconfirmed trial reverted")
    with connect() as port:
        transfer(port, data)
    wait_confirmed(None, "2.0.0", None)
    reset(args.probe)
    wait_confirmed(None, "2.0.0", None)
    with connect() as port:
        require(info(port), BLUE)
    print("PASS blue persisted across reset")


if __name__ == "__main__":
    main()
