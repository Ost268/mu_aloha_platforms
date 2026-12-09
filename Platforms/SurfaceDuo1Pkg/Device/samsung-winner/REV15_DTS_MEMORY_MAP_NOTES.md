# Samsung WINNERLTE Rev15: proposed EDK2 memory map (NOT FLASH READY)

This branch was checked against the **uploaded 1.1 MB `fdt(1).dts`**, identifying itself as `Samsung WINNERLTE PROJECT Rev15` / `SM8150 V2`, as well as the OEM
`firmware_oem_F900F_winner/output/UEFI/BOOT.XF.3.0.c2-00019-SM8150LZB-1/RawFiles/uefiplat.cfg`.

The original Samsung **OEM** file is the reference; this branch modifies the **Project Aloha device copy** `Binaries/RawFiles/uefiplat.cfg` and `Library/PlatformMemoryMapLib/PlatformMemoryMapLib.c`. **Do not copy the altered file back into the OEM firmware repository**.

## C memory-map changes

- `0x9BC00000-0x9C400000`: no longer boot-services `Sched Heap` (DTS camera/video reservations).
- Original conventional `0xC0300000-0x140000000` split around the following **fixed DTS carveouts**; their entries are reserved and **not** EFI conventional memory:

| Start | Exclusive end | DTS purpose |
| --- | --- | --- |
| 0xC1100000 | 0xC1300000 | `ss_plog` |
| 0xC1300000 | 0xC1400000 | `ramoops` |
| 0xC1400000 | 0xC1C00000 | `sec_debug_region` |
| 0xC1C00000 | 0xC1C01000 | `sec_debug_autocomment` |
| 0xC2000000 | 0xD6000000 | `camera_mem_region` |
| 0xFF000000 | 0x100000000 | `qseecom_ta_region` |
| 0x100000000 | 0x10AD00000 | `sec_debug_rdx_bootdev` (`no-ship`; conservatively exclude) |

**Candidate** conventional intervals: C0300000-C1100000, C1C01000-C2000000, D6000000-FF000000, 10AD00000-140000000.
These only mean they do not hit the enumerated DTS carveouts; other firmware reservations may exist.

- `SMMU` MMIO primary interval updated to `0x15000000 + 0x100000` and secondary `0x15182000 + 0x1000` (DTS secondary register length is 0x20, rounded up to page size). Preserve all other MMIO mappings pending driver audit.
- Display framebuffer `0x9C400000-0x9E400000` unchanged.

## uefiplat.cfg (experimental)

The Project Aloha copy flags the OEM's DXE/scheduler heap spans within ADSP/camera/video DTS reserved areas as reserved, and provides a provisional low DXE heap above `0xC0300000`. It also stops MLVM_APSS at `0xA4C00000` before secure CDSP. The OEM file uses different boot-stage allocations; **changing those allocations might break pre-EDK2 firmware boot**. Do not assume both maps are consumed simultaneously or are interchangeable.

## Remaining blockers

1. **Firmware allocations/HOB ownership**: determine which stage consumes `uefiplat.cfg`, the role of `PlatformMemoryMapLib`, and whether the relocated heap works at SEC/DXE initialization. Existing OEM allocations may rely on fixed pointers.
2. **RamPartitionDxe**: ensure it excludes `0xB0000000-0xB0400000` (TIMA/RKP), `0xB0400000-0xB2400000` (UH heap), `0xB3900000-0xB9900000` (modem shared) and the hole `0xB9900000-0xC0000000`, and that upper DDR begins at `0x200000000` where required.
3. **Hypervisor/OEM Boot Info conflict**: OEM `Boot Info` at `0x85CF0000-0x85D00000` falls within DTS hypervisor reservation `0x85700000-0x85D00000`. Not relocated, as firmware consumers are unknown.
4. **C vs CFG fixed buffers**: the FV, stack, log, `Info Blk` and CPU/SEC scratch ranges differ. This is not a verified common map.
5. The DTS has dynamically allocated `shared-dma-pool` carveouts without fixed `reg`; their eventual runtime placement cannot be inferred from this file. Also check secure firmware reservations not present in the Linux DTS.
6. Review actual C header's `ARM_MEMORY_REGION_DESCRIPTOR_EX` semantics and memory caching; reserved descriptions do not by themselves guarantee all cores/IOMMUs avoid the region.
7. Build and verify boot logs / HOB / `GetMemoryMap` output before **any** flash. Retain the proven recovery image.

## Static validation

The modified C file's four candidate DXE heaps were checked against all fixed carveouts listed above, with **no overlap**. The CFG entries are internally non-overlapping in their `[MemoryMap]` section. The C file's conditional `RAM Partition`/`PStore` alternatives must be evaluated using the actual `USE_MEMORY_FOR_SERIAL_OUTPUT` build define; a naive parser sees both branches and flags false conflicts.

**No full UEFI build or on-device boot has been performed.**
