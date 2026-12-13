# Source and dependency notes

The sample uses SampleX's ThreadX and USBX submodules.
[scripts/build.sh](scripts/build.sh) pins these dependencies.

- [NXP HAL](https://github.com/zephyrproject-rtos/hal_nxp/tree/76ba66a66edccd8b15a47ed371bb12625a4e3128/mcux/mcux-sdk-ng)
  supplies NXP device headers, clocks, reset, watchdog, flash, PHY and
  EHCI drivers under BSD-3-Clause.
- [CMSIS Core](https://github.com/zephyrproject-rtos/CMSIS_6/tree/1c1840af7a7e757d6e2fec3ddb0e5ce0dfcc93c8/CMSIS/Core)
  supplies Arm Cortex-M33 headers under Apache-2.0.
- [MCUboot](https://github.com/zephyrproject-rtos/mcuboot/tree/40b6c74e09550bb62efb197c9fb5a407e6299abf)
  supplies bootutil, ThreadX port headers, the key table and imgtool under
  Apache-2.0. The target provides the flash backend and entry point.
  The pinned tree includes Mbed TLS ASN.1 support under Apache-2.0 and
  [TinyCrypt and micro-ecc](https://github.com/zephyrproject-rtos/mcuboot/blob/40b6c74e09550bb62efb197c9fb5a407e6299abf/ext/tinycrypt/LICENSE)
  with their own BSD notices. TinyCrypt is a legacy backend used here for
  demonstration. Review crypto support and maintenance before product use.

Board pin assignments, clock and PHY setup were informed by NXP's
[FRDM-MCXN236 Zephyr board files](https://github.com/zephyrproject-rtos/zephyr/tree/41dcb539e918ca648b61ce9949dec46ae97274e2/boards/nxp/frdm_mcxn236).
USBX control transfer handling follows the USBX device stack and NXP EHCI
driver interfaces. Retain applicable notices and licenses from the source
distributions when redistributing a built image.
