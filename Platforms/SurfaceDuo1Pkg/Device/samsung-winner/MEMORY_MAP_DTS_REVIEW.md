# WINNER / SM8150 memory-map DTS review (draft)

This branch is **NOT FLASH-READY**. It is a proposed allocation review against the WINNERLTE Rev15 DTS excerpts, **not** a validated bootloader/UEFI memory map. Original `main` is unchanged.

## Changes

- `Binaries/RawFiles/uefiplat.cfg`: the 0x99E00000-0x9BA00000 ADSP overlap and 0x9BA00000-0x9C000000 camera/video overlap are marked reserved, not UEFI heap. A provisional 14 MiB low DXE heap is specified at 0xC0300000-0xC1100000. MLVM_APSS ends at 0xA4C00000 instead of overlapping the DTS CDSP secure region.
- `Library/PlatformMemoryMapLib/PlatformMemoryMapLib.c`: 0x9BC00000-0x9C400000 is marked reserved for camera/video instead of a boot-services scheduler heap. The giant conventional heap 0xC0300000-0x140000000 is split around Samsung logs/debug (0xC1100000-0xC1C01000) and camera (0xC2000000-0xD6000000). The remaining conventional ranges require *full* DTS and firmware cross-check.
- Preserved the display reservation 0x9C400000-0x9E400000.

## Blocking review before a hardware boot

1. **Validate the complete board DTS**, not just the previously identified carveouts. The later high heap (0xD6000000-0x140000000) and provisional low heap may contain further reservations. Check actual DDR layout and `RamPartitionDxe` policy.
2. **Prove the two files' roles in the boot chain**. One is Qualcomm configuration and one defines EDK2 descriptors. Advertised region removals/relocations may affect bootloader allocations; the new 14 MiB provisional low DXE heap is not confirmed sufficient.
3. **Reconcile the remaining critical discrepancy**: CFG Boot Info 0x85CF0000-0x85D00000 intersects C/DTS hypervisor range 0x85700000-0x85D00000. Do not relocate this before tracing its consumers.
4. **Reconcile the remaining low DDR differences**: FV Region, scheduler, UEFI stack/log/info block, QTEE and secure regions, and the 0x9E400000-0x9F800000 reserved region differ across the two sources.
5. MMIO descriptors (QTIMER, SMMU, overlapping USB_MP_RUMI1/RUMI2) **were intentionally not changed**. Verify driver-specific MMIO windows before adjusting them.
6. Build a debug UEFI, inspect the actual memory map and memory resource HOBs at runtime and verify no intersection with TZ/ADSP/camera/video regions; maintain your known-good recovery method.

## Source

- `main` of `Ost268/mu_aloha_platforms` (original files).
- Samsung WINNERLTE PROJECT Rev15 DTS ranges cited in the review conversation. Full DTS was not obtainable in the current revision session. Numbers beyond those excerpts are **not verified**.

No claim of successful build, boot, or safe flashing is made.
