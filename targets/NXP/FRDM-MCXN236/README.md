# Signed USB firmware updates on the FRDM-MCXN236

This [SampleX #74](https://github.com/eclipse-threadx/samplex/issues/74) example
uses ThreadX, USBX CDC-ACM and MCUboot. The RGB LED shows which firmware is running.

| Image | LED | Behavior |
| --- | --- | --- |
| 1.0.0 | Green pulse | Starts the board and accepts updates. |
| 1.1.0 | Blue pulse | Triggers a watchdog reset to demonstrate rollback to green. |
| 2.0.0 | Blue pulse | Confirms the update and stays blue after reset. |

Connect two USB data cables. J10 provides MCU-Link programming and logs at
115200 baud, 8N1. J11 carries firmware updates.

## Build the three images

Use Linux with Git, a host C compiler, Arm GNU Toolchain with newlib,
CMake 3.20+, Ninja and Python 3.10+. Start in the SampleX root.

```sh
git submodule update --init libs/threadx libs/usbx
cd targets/NXP/FRDM-MCXN236
python3 -m venv _deps/venv
. _deps/venv/bin/activate
python -m pip install pyocd==0.43.1 pyserial==3.5 cryptography==46.0.5 intelhex==2.3.0 click==8.3.1 cbor2==5.8.0 pyyaml
scripts/build.sh
```

The script runs the host protocol tests, fetches [pinned dependencies](NOTICE.md)
into `_deps`, and builds, signs and verifies each image. To reuse existing
checkouts, set `HAL_ROOT` to the directory containing `nxp` and `cmsis_6`
and `MCUBOOT_ROOT` to the MCUboot checkout.

The script creates a P-256 development key at `_deps/dev.pem`. Keep it private.
To use your own key, set `SIGNING_KEY` to its absolute path before building.
MCUboot embeds the public key. Provision the board again when changing keys.

## Install green

**Provisioning erases the bootloader region and both firmware slots.**
Use an unlocked development board. Close other programs using J11 and
replace `YOUR_MCU_LINK_ID` with the probe ID printed by pyOCD.

```sh
python -m pyocd list
python tools/provision.py --probe YOUR_MCU_LINK_ID
sleep 6
python tools/update.py
```

The provisioning tool installs MCUboot and green firmware through J10,
checks the flash contents and resets the board. Expect `1.0.0 green confirmed`.

## Update over J11

To try rollback, run this command while green is active.

```sh
python tools/update.py build/trial/trial.signed.bin --expect-revert
```

The LED pulses blue. The trial stops feeding the watchdog. After about
eight seconds, J10 reports `MCUboot: watchdog reset` and the LED returns to green.

Install the permanent blue update.

```sh
python tools/update.py build/blue/blue.signed.bin
python tools/update.py
```

Expect `2.0.0 blue confirmed`. Press reset to check that blue persists.
The device accepts newer versions. Provision green again to repeat the demo.

The uploader finds J11 by its development USB ID `cafe:2336`. With several
boards attached, specify the port with `--port /dev/ttyACM1`. After an
interrupted download, reconnect and rerun the upload. Use J10 to recover
the board if both slots fail validation.

## How the update works

1. The host sends a 16-byte header containing `SXU1`, the image length,
   CRC32 and the bitwise complement of the length. Integers are little-endian.
2. The device replies `READY`. The host sends 512-byte chunks and a final
   chunk of up to 512 bytes. It waits for `OK` after each intermediate chunk.
3. The ThreadX application checks the version and layout, writes the inactive
   slot and verifies each write. Once the CRC matches, it marks the image
   for trial, replies `REBOOT` and resets.
4. MCUboot checks the P-256 signature and starts the selected image in SRAM.
   The app confirms after USB and timer initialization and several heartbeat
   ticks. A reset before confirmation triggers rollback.

## Memory layout

| Region | Inclusive addresses | Size |
| --- | --- | --- |
| MCUboot in main flash | `0x00000000–0x00007fff` | 32 KiB |
| Slot A | `0x00020000–0x0003ffff` | 128 KiB |
| Slot B | `0x00080000–0x0009ffff` | 128 KiB |
| Image load window in SRAM | `0x20000000–0x2001dfff` | 120 KiB |
| Boot code and stack in SRAM | `0x20020000–0x2002ffff` | 64 KiB |

MCUboot uses RAM-load with revert. Both slots share the same application
layout. A 1 KiB header precedes the vector table at `0x20000400`. MCUboot
passes the active slot address at `0x2001fff0`. The flash driver erases
8 KiB sectors and programs 16-byte phrases. The green image includes a
confirmed trailer. The device creates the trailer for each USB update.

## Run the tests

Run `scripts/build.sh --host-only` for the C99 parser and CRC tests.
For the hardware suite, start with confirmed green and both cables connected.

```sh
python tools/test_update.py --probe YOUR_MCU_LINK_ID
```

The suite finishes on confirmed blue. Add `--power-cut` to test power loss
between writes. At the prompt, unplug both cables, wait for the LEDs to go
dark, then reconnect both cables. See [test results](TESTING.md).
