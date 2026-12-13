# FRDM-MCXN236 verification

Tested on 13 December 2026 with a physical FRDM-MCXN236, on-board
MCU-Link CMSIS-DAP V3.146 and a Linux host. J10 carried logs at 115200 baud
and J11 carried binary CDC traffic. The [README](README.md) describes the
commands and the destructive provisioning step.

| Check | Observed result |
| --- | --- |
| Host C99 protocol tests | Magic, length boundaries, complement and incremental CRC passed |
| Clean builds | Green, trial and blue built successfully. imgtool verified all three signatures. |
| Invalid transfers | Oversize, short length, invalid complement, older version and CRC mismatch rejected |
| Transport recovery | Reopened port and idle timeout both allowed a fresh request |
| Interrupted update | Reset after 8 KiB retained confirmed green |
| Physical power loss | After 8 KiB both cables were removed and reconnected. CMC reset status was 0x6 with POR set, slot A active and slot B header and magic erased |
| Image authentication | Altered signature and altered payload with valid transport CRC each rebooted into green |
| Hung trial | Blue 1.1.0 stopped servicing WWDT0. J10 reported watchdog reset after eight seconds and MCUboot selected green 1.0.0 |
| Confirmed update | Blue 2.0.0 confirmed and remained selected after reset |
