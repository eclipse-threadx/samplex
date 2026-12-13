# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.20)
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR cortex-m33)
set(CMAKE_C_COMPILER arm-none-eabi-gcc)
set(CMAKE_ASM_COMPILER arm-none-eabi-gcc)
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
project(mcxn236 C ASM)
set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(HAL_ROOT "" CACHE PATH "Directory containing nxp and cmsis_6")
set(sdk ${HAL_ROOT}/nxp/mcux/mcux-sdk-ng)
set(device ${sdk}/devices/MCX/MCXN/MCXN236)
set(root ${CMAKE_CURRENT_SOURCE_DIR}/../../..)
if(NOT EXISTS ${device}/MCXN236.h OR NOT EXISTS ${HAL_ROOT}/cmsis_6/CMSIS/Core/Include/core_cm33.h)
    message(FATAL_ERROR "Set HAL_ROOT as described in README.md")
endif()
set(cpu -mcpu=cortex-m33 -mthumb -mfloat-abi=soft)
add_compile_options(${cpu} -Os -g3 -ffunction-sections -fdata-sections -Wall)
add_compile_definitions(CPU_MCXN236VDF TX_SINGLE_MODE_SECURE NDEBUG)
set(THREADX_ARCH cortex_m33)
set(THREADX_TOOLCHAIN gnu)
add_subdirectory(${root}/libs/threadx threadx)
add_executable(board.elf app/startup.c app/main.c lib/bsp/board.c
    ${device}/system_MCXN236.c ${device}/drivers/fsl_clock.c ${device}/drivers/fsl_reset.c)
target_include_directories(board.elf PRIVATE ${root}/bsp/include ${device} ${device}/drivers
    ${device}/../periph1 ${sdk}/drivers/common ${HAL_ROOT}/cmsis_6/CMSIS/Core/Include)
target_link_libraries(board.elf PRIVATE threadx)
set(script ${CMAKE_CURRENT_SOURCE_DIR}/app/ram.ld)
set_property(TARGET board.elf PROPERTY LINK_DEPENDS ${script})
target_link_options(board.elf PRIVATE ${cpu} -nostartfiles --specs=nosys.specs
    -T${script} -Wl,--gc-sections,-Map=board.map)
add_custom_command(TARGET board.elf POST_BUILD BYPRODUCTS board.bin
    COMMAND arm-none-eabi-objcopy -O binary board.elf board.bin
    COMMAND arm-none-eabi-size board.elf)

set(ux ${root}/libs/usbx)
set(usb ${sdk}/middleware/usb)
# Build the USBX device stack and CDC-ACM class.
file(GLOB core CONFIGURE_DEPENDS ${ux}/common/core/src/ux_device_stack*.c
    ${ux}/common/core/src/ux_system*.c ${ux}/common/core/src/ux_utility*.c)
file(GLOB cdc CONFIGURE_DEPENDS ${ux}/common/usbx_device_classes/src/ux_device_class_cdc_acm*.c)
target_sources(board.elf PRIVATE ${core} ${cdc}
    ${usb}/device/usb_device_ehci.c ${usb}/phy/usb_phy.c
    app/usb_cdc.c lib/usb/dcd.c ${sdk}/drivers/common/fsl_common_arm.c)
target_include_directories(board.elf PRIVATE lib/usb ${usb}/include ${usb}/device ${usb}/phy
    ${ux}/ports/cortex_m33/gnu/inc ${ux}/common/core/inc ${ux}/common/usbx_device_classes/inc)
target_compile_definitions(board.elf PRIVATE UX_DEVICE_SIDE_ONLY
    UX_DEVICE_CLASS_CDC_ACM_TRANSMISSION_DISABLE UX_DEVICE_CLASS_CDC_ACM_WRITE_AUTO_ZLP
    UX_MAX_SLAVE_CLASS_DRIVER=1 UX_MAX_SLAVE_INTERFACES=2 UX_MAX_DEVICE_ENDPOINTS=3 UX_MAX_DEVICE_INTERFACES=2)

set(FIRMWARE "green" CACHE STRING "Signed image: green, trial, or blue")
set_property(CACHE FIRMWARE PROPERTY STRINGS green trial blue)
include(boot/update.cmake)
