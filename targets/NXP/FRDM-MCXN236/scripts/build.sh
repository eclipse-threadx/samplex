#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Build with exact revisions. Reuse matching checkouts.
set -euo pipefail
cd "$(dirname "$0")/.."
HAL_ROOT=${HAL_ROOT:-"$PWD/_deps"}
MCUBOOT_ROOT=${MCUBOOT_ROOT:-"$PWD/_deps/mcuboot"}
python=${PYTHON:-python3}
out=${BUILD_ROOT:-"$PWD/build"}
key=${SIGNING_KEY:-"$PWD/_deps/dev.pem"}
mkdir -p "$out" _deps

pinned_checkout() {
    local path=$1 repo=$2 revision=$3
    if [[ ! -e "$path" ]]; then
        git init -q "$path"
        git -C "$path" remote add origin "https://github.com/zephyrproject-rtos/$repo.git"
        git -C "$path" fetch --depth 1 origin "$revision"
        git -C "$path" checkout -q --detach "$revision"
    fi
    if [[ "$(git -C "$path" rev-parse HEAD)" != "$revision" ]]; then
        echo "Expected $repo at $revision in $path" >&2
        exit 1
    fi
}

cc -std=c99 -pedantic -Wall -Wextra -Werror -I../../../apps/usb_firmware_update \
    tools/test_protocol.c ../../../apps/usb_firmware_update/protocol.c -o "$out/test_protocol"
"$out/test_protocol"
if [[ ${1:-} == --host-only ]]; then exit 0; fi

pinned_checkout "$HAL_ROOT/nxp" hal_nxp 76ba66a66edccd8b15a47ed371bb12625a4e3128
pinned_checkout "$HAL_ROOT/cmsis_6" CMSIS_6 1c1840af7a7e757d6e2fec3ddb0e5ce0dfcc93c8
pinned_checkout "$MCUBOOT_ROOT" mcuboot 40b6c74e09550bb62efb197c9fb5a407e6299abf
if [[ ! -e "$key" ]]; then
    (umask 077; "$python" "$MCUBOOT_ROOT/scripts/imgtool.py" keygen -k "$key" -t ecdsa-p256)
fi
for mode in green trial blue; do
    cmake -S . -B "$out/$mode" -G Ninja "-DHAL_ROOT=$HAL_ROOT" \
        "-DFIRMWARE=$mode" "-DMCUBOOT_ROOT=$MCUBOOT_ROOT" \
        "-DSIGNING_KEY=$key" "-DPython3_EXECUTABLE=$(command -v "$python")"
    cmake --build "$out/$mode" --parallel 6
done
