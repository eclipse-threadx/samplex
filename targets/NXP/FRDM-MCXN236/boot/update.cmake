# SPDX-License-Identifier: MIT
set(MCUBOOT_ROOT "" CACHE PATH "MCUboot checkout")
set(SIGNING_KEY "${CMAKE_CURRENT_SOURCE_DIR}/_deps/dev.pem" CACHE FILEPATH "Development P-256 key")
set(m ${MCUBOOT_ROOT})
set(b ${m}/boot/bootutil)
set(tc ${m}/ext/tinycrypt/lib)
set(asn ${m}/ext/mbedtls-asn1)
set(fmu ${sdk}/components/flash/mflash/mcxnx4x_fmu)
if(NOT EXISTS "${m}/boot/threadx/src/keys.c" OR NOT EXISTS "${SIGNING_KEY}")
    message(FATAL_ERROR "Set MCUBOOT_ROOT and SIGNING_KEY (see README)")
endif()
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(imgtool ${Python3_EXECUTABLE} ${m}/scripts/imgtool.py)
add_custom_command(OUTPUT pubkey.c COMMAND ${imgtool} getpub -k ${SIGNING_KEY} -o pubkey.c
    DEPENDS ${SIGNING_KEY} VERBATIM)

add_library(platform STATIC ${sdk}/drivers/wwdt/fsl_wwdt.c boot/flash.c ${fmu}/mflash_drv.c
    ${b}/src/bootutil_public.c ${b}/src/bootutil_area.c
    ${device}/drivers/fsl_clock.c ${device}/drivers/fsl_reset.c ${device}/system_MCXN236.c)
target_include_directories(platform PUBLIC ${sdk}/drivers/wwdt boot ${m}/boot/threadx/include ${b}/include
    ${tc}/include ${asn}/include ${fmu} ${fmu}/.. ${root}/bsp/include
    ${device} ${device}/drivers ${device}/../periph1 ${sdk}/drivers/common
    ${HAL_ROOT}/cmsis_6/CMSIS/Core/Include)
target_compile_options(platform PRIVATE -fno-delete-null-pointer-checks)

function(bare_image name ld)
    target_link_libraries(${name}.elf PRIVATE platform)
    set(path ${CMAKE_CURRENT_SOURCE_DIR}/${ld})
    set_property(TARGET ${name}.elf PROPERTY LINK_DEPENDS ${path})
    target_link_options(${name}.elf PRIVATE ${cpu} -nostartfiles --specs=nosys.specs
        -T${path} -Wl,--gc-sections,-Map=${name}.map)
    add_custom_command(TARGET ${name}.elf POST_BUILD BYPRODUCTS ${name}.bin
        COMMAND arm-none-eabi-objcopy -O binary ${name}.elf ${name}.bin
        COMMAND arm-none-eabi-size ${name}.elf)
endfunction()

add_executable(mcuboot.elf boot/start.c lib/bsp/board.c ${sdk}/drivers/common/fsl_common_arm.c pubkey.c ${m}/boot/threadx/src/keys.c
    ${b}/src/bootutil_find_key.c ${b}/src/bootutil_img_hash.c ${b}/src/bootutil_misc.c
    ${b}/src/bootutil_loader.c ${b}/src/fault_injection_hardening.c ${b}/src/image_ecdsa.c
    ${b}/src/image_validate.c ${b}/src/loader.c ${b}/src/swap_scratch.c ${b}/src/ram_load.c ${b}/src/tlv.c
    ${tc}/source/ecc.c ${tc}/source/ecc_dsa.c ${tc}/source/sha256.c ${tc}/source/utils.c
    ${asn}/src/asn1parse.c ${asn}/src/platform_util.c)
bare_image(mcuboot boot/boot.ld)

add_executable(provision.elf boot/provision.c lib/bsp/board.c)
bare_image(provision app/ram.ld)
target_include_directories(board.elf PRIVATE app)
target_link_options(board.elf PRIVATE -Wl,--defsym=SIGNED_APP=1)
target_link_libraries(board.elf PRIVATE platform)
target_sources(board.elf PRIVATE app/update.c ${root}/apps/usb_firmware_update/protocol.c)
target_include_directories(board.elf PRIVATE ${root}/apps/usb_firmware_update)
target_compile_definitions(board.elf PRIVATE USB_UPDATE)
if(FIRMWARE STREQUAL "green")
    set(version 1.0.0)
    set(extra --pad --confirm)
elseif(FIRMWARE STREQUAL "blue")
    set(version 2.0.0)
    target_compile_definitions(board.elf PRIVATE BLUE_LED)
elseif(FIRMWARE STREQUAL "trial")
    set(version 1.1.0)
    target_compile_definitions(board.elf PRIVATE BLUE_LED SKIP_CONFIRM)
else()
    message(FATAL_ERROR "Expected green, blue or trial")
endif()
target_compile_definitions(board.elf PRIVATE APP_VERSION="${version}")
add_custom_command(OUTPUT ${FIRMWARE}.signed.bin
    COMMAND ${imgtool} sign -k ${SIGNING_KEY} --align 16 --max-align 16 -H 0x400
        --pad-header -L 0x20000000 -S 0x20000 -v ${version} ${extra}
        board.bin ${FIRMWARE}.signed.bin
    COMMAND ${imgtool} verify -k ${SIGNING_KEY} ${FIRMWARE}.signed.bin
    DEPENDS board.elf board.bin ${SIGNING_KEY} VERBATIM)
add_custom_target(signed ALL DEPENDS ${FIRMWARE}.signed.bin)
