# SPDX-License-Identifier: MIT
"""Install MCUboot and confirmed v1 on the FRDM-MCXN236 over MCU-Link."""
import argparse
import struct
import time
from pathlib import Path

from pyocd.core.helpers import ConnectHelper

BASE = 0x20000000
STATUS = BASE + 0x3FF0
FIRST = 0x20000
SECOND = 0x80000
SIZE = 0x20000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", required=True)
    parser.add_argument("--build", type=Path, default=Path("build/green"))
    args = parser.parse_args()
    helper = (args.build / "provision.bin").read_bytes()
    boot = (args.build / "mcuboot.bin").read_bytes()
    green = (args.build / "green.signed.bin").read_bytes()
    sp, pc = struct.unpack_from("<II", helper)
    if not (sp == BASE + 0x30000 and BASE < pc < BASE + len(helper) <= STATUS
            and len(boot) <= 0x8000 and struct.unpack_from("<I", boot)[0] == sp
            and len(green) == SIZE and green[:4] == bytes.fromhex("3db8f396")
            and green[20:24] == b"\x01\0\0\0" and green[-32] == 1):
        parser.error("expected an intact FRDM-MCXN236 green build")
    with ConnectHelper.session_with_chosen_probe(
        unique_id=args.probe, target_override="cortex_m", frequency=4000000,
        connect_mode="halt", resume_on_disconnect=True
    ) as session:
        if "MCXN236" not in session.probe.product_name.upper():
            raise RuntimeError("expected on-board FRDM-MCXN236 MCU-Link")
        cpu = session.target.selected_core
        cpu.reset()
        time.sleep(0.2)
        cpu.halt()
        if cpu.read_core_register("xpsr") & 0x1ff:
            raise RuntimeError("halted in exception, retry after reset")
        try:
            for addr, buf in ((BASE, helper), (BASE + 0x4000, boot.ljust(0x8000, b"\xff")),
                              (BASE + 0xc000, green)):
                cpu.write_memory_block8(addr, list(buf))
                if bytes(cpu.read_memory_block8(addr, len(buf))) != buf:
                    raise RuntimeError("SRAM readback failed")
            cpu.write32(STATUS, 0)
            cpu.write32(0xe000ed08, BASE)
            for reg, val in (("control", 0), ("primask", 1), ("basepri", 0),
                             ("msp", sp), ("xpsr", 0x01000000), ("pc", pc)):
                cpu.write_core_register(reg, val)
            cpu.resume()
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                status = cpu.read32(STATUS)
                if status >= 5:
                    break
                time.sleep(.05)
            if status != 5:
                cpu.halt()
                raise RuntimeError(f"programmer status {status:#x}, pc={cpu.read_core_register('pc'):#x}")
            cpu.halt()
            for addr, data in ((0, boot), (FIRST, green), (SECOND, b"\xff" * SIZE)):
                if bytes(cpu.read_memory_block8(addr, len(data))) != data:
                    raise RuntimeError(f"flash readback failed at {addr:#x}")
                print(f"Verified {len(data)} bytes at {addr:#x}")
        finally:
            cpu.reset()


if __name__ == "__main__":
    main()
