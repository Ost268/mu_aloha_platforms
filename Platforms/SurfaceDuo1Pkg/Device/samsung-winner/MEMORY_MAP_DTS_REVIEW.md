# Samsung WINNER LTE Rev15 / SM8150: proposed UEFI memory map

**Review-only files. NOT FLASH-READY.** The `main` branch has not been changed.

## Exact sources

- User-supplied `fdt(1).dts` (Samsung WINNERLTE PROJECT Rev15; reserved-memory node).
- `Ost268/firmware_oem_F900F_winner` original BOOT.XF.3.0.c2-00019-SM8150LZB-1 `RawFiles/uefiplat.cfg`.
- `Ost268/mu_aloha_platforms` `main` `PlatformMemoryMapLib.c`.

**Important**: Qualcomm OEM `uefiplat.cfg` and the EDK2 C map may describe different boot stages and do not have interchangeable allocations. The proposed CFG is not a byte-for-byte replacement for the verified OEM CFG.

## Proposed C descriptor changes

- 0x9BC00000-0x9C400000: reserve camera/video PIL instead of advertising scheduler boot-services memory.
- 0xC0300000-0x140000000: split formerly monolithic conventional DXE heap into the candidate free intervals:
  - C0300000-C1100000
  - C1C01000-C2000000
  - D6000000-FF000000
  - 10AD00000-140000000
- Insert explicit reserved descriptors for DTS carveouts:
  - C1100000-C1300000 Samsung persistent log
  - C1300000-C1400000 RAMOOPS
  - C1400000-C1C00000 SEC debug
  - C1C00000-C1C01000 SEC debug autocomment
  - C2000000-D6000000 camera memory
  - FF000000-100000000 QSEE trusted apps
  - 100000000-10AD00000 Samsung SEC debug RDX boot-device
- Preserve 9C400000-9E400000 display reservation.
- Do not change MMIO register windows without driver-level evidence.

## Proposed CFG differences from OEM

- 99E00000-9BA00000 (OEM calls DXE heap) marked reserved, as it intersects the DTS ADSP region 99300000-9BA00000.
- 9BA00000-9C400000 (OEM scheduler and unlisted tail) marked camera/video reserved, matching DTS.
- MLVM_APSS shortened to end exactly at A4C00000, avoiding the DTS CDSP secure region starting there.
- No new high-memory DXE heap added to the OEM-style CFG.

## Further blockers

1. OEM CFG `Boot Info` 85CF0000-85D00000 lies in the DTS hypervisor carveout 85700000-85D00000; its original boot-stage meaning must be traced, **not** indiscriminately moved.
2. C and CFG still disagree about boot FV, ABOOT FV, UEFI stack, log, QTEE and scheduler structure. Establish runtime loader/firmware stage usage before merging.
3. DTS dynamic-size CMA/secure-display/adsp memory pools have no fixed physical address; their placement cannot be validated only from `reg` entries.
4. DTS fixed `uh_heap_region`, `tima_region`, `rkp_region`, `modem_shared_mem_region`, `qseecom_region` and `cdsp_sec_regions` lie in memory managed or later supplied by RamPartitionDxe; confirm that firmware and OS treat them as unavailable. Do not blanket-convert the 0xA0000000-0xC0000000 range to conventional memory.
5. The DTS gives RAM banks 80000000-B9900000, C0000000-180000000 and 200000000-400000000. Confirm `RamPartitionDxe` does not expose the gaps as RAM and does not expose only RAM from 180000000 onward.
6. Existing MMIO `SMMU`, `QTIMER`, and overlapping `USB_MP_RUMI` windows require chipset-driver review; intentionally left unchanged.
7. Actual binary EDK2/Qualcomm boot components may rely on fixed **old** heap addresses. The CFG patch changes boot-stage allocation classes and may break boot. Verify the execution path, effective HOBs, and `GetMemoryMap()` before any flash.

## Validation performed

- Parsed all static DDR descriptors in both revised files and checked interval overlaps. The CFG has zero overlaps. The C table has no overlap within any single preprocessor configuration; a text-only analyzer reports the two mutually exclusive `USE_MEMORY_FOR_SERIAL_OUTPUT` branches against each other, which is not a runtime conflict.
- No firmware compilation, physical memory tracing, runtime test, or hardware boot performed.

Do not deploy to the device until the blocking conditions are resolved.
