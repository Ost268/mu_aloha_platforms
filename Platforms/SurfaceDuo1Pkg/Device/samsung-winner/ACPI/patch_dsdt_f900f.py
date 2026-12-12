#!/usr/bin/env python3
"""Patch the stock F900F DSDT using verified WINNERLTE Rev15 FDT resources.

This script does NOT invent PMIC button/ADC mappings or Windows touch HIDs.
The generated AML is test-only until ASL compilation and on-device PnP checks pass.
"""
import argparse
import pathlib
import shutil
import subprocess
import tempfile

SE19 = r'''
        // F900F: QUPv3 SE19, cover-panel I2C controller.
        // Matches /soc/i2c@c88000 in WINNERLTE Rev15 FDT.
        Device (IC20)
        {
            Name (_HID, "QCOM0511")
            Alias (PSUB, _SUB)
            Name (_UID, 0x14)
            Name (_DEP, Package (0x02) { PEP0, QGP0 })
            Name (_CCA, Zero)
            Method (_CRS, 0, NotSerialized)
            {
                Return (ResourceTemplate ()
                {
                    Memory32Fixed (ReadWrite, 0x00C88000, 0x00004000)
                    Interrupt (ResourceConsumer, Level, ActiveHigh, Exclusive, ,, )
                    {
                        0x00000268
                    }
                })
            }
        }
'''

TSC2 = r'''
        // F900F cover touch, Samsung SEC TS, 7-bit I2C address 0x48.
        // PRP0001 advertises compatible properties, not a Windows driver.
        Device (TSC2)
        {
            Name (_HID, "PRP0001")
            Name (_UID, 0x02)
            Name (_DEP, Package (0x03) { PEP0, GIO0, IC20 })
            Method (_CRS, 0, NotSerialized)
            {
                Return (ResourceTemplate ()
                {
                    I2cSerialBusV2 (0x0048, ControllerInitiated, 0x00061A80,
                        AddressingMode7Bit, "\\_SB.IC20",
                        0x00, ResourceConsumer, , Exclusive, )
                    GpioInt (Level, ActiveLow, ExclusiveAndWake, PullNone, 0x0000,
                        "\\_SB.GIO0", 0x00, ResourceConsumer, , )
                    {
                        0x0098
                    }
                })
            }
            Name (_DSD, Package (0x02)
            {
                ToUUID ("daffd814-6eba-4d8c-8a91-bc9bbf4aa301"),
                Package (0x04)
                {
                    Package (0x02) { "compatible", "sec,sec_ts" },
                    Package (0x02) { "firmware-name", "tsp_sec/y761_winner.bin" },
                    Package (0x02) { "touchscreen-size-x", 0x02D0 },
                    Package (0x02) { "touchscreen-size-y", 0x0500 }
                }
            })
        }
'''

def replace_once(text, old, new, label):
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"{label}: expected exactly one matching anchor, got {n}")
    return text.replace(old, new, 1)

def patch(source):
    # Stock Qualcomm DSDT has two constructs modern ACPICA refuses to compile:
    # _CLS must be a Package, and aliasing a method to _HID hides it from iasl.
    # Preserve the USB HID's dynamic URSI() behavior with a forwarding method.
    source = replace_once(source,
                          "Name (_CLS, 0x0003000000000000)",
                          "Name (_CLS, Package (0x03) { 0x03, Zero, Zero })",
                          "GPU0 _CLS type")
    source = replace_once(source,
                          "Alias (URSI, _HID)",
                          "Method (_HID, 0, NotSerialized) { Return (URSI ()) }",
                          "URS0 dynamic HID")
    if "Device (IC20)" in source or "Device (TSC2)" in source:
        raise RuntimeError("Already patched; refusing to duplicate IC20/TSC2")
    source = replace_once(source, "        Device (SPI4)",
                          SE19 + "\n        Device (SPI4)", "SE19 host")
    start = source.index("        Device (TSC1)")
    end = source.index("        Name (PCFA", start)
    touch = source[start:end]
    touch = replace_once(touch, "I2cSerialBusV2 (0x0001, ControllerInitiated",
                         "I2cSerialBusV2 (0x0049, ControllerInitiated", "TSC1 I2C address")
    touch = replace_once(touch, "GpioInt (Edge, ActiveLow, ExclusiveAndWake, PullUp",
                         "GpioInt (Level, ActiveLow, ExclusiveAndWake, PullNone", "TSC1 IRQ trigger")
    touch = replace_once(touch, "0x001F\n", "0x0057\n", "TSC1 GPIO pin")
    return source[:start] + touch + TSC2 + "\n" + source[end:]

def update_aml(original):
    if not shutil.which("iasl"):
        raise RuntimeError("iasl missing (install acpica-tools); original AML is untouched")
    original = original.resolve()
    with tempfile.TemporaryDirectory(prefix="f900f-acpi-") as workdir:
        work = pathlib.Path(workdir)
        tmp = work / "DSDT.aml"
        shutil.copy2(original, tmp)
        subprocess.run(["iasl", "-d", str(tmp)], check=True, cwd=work)
        dsl = work / "DSDT.dsl"
        revised = work / "DSDT_F900F.dsl"
        revised.write_text(patch(dsl.read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run(["iasl", "-tc", "-p", str(work / "DSDT_F900F"),
                        str(revised)], check=True, cwd=work)
        output = work / "DSDT_F900F.aml"
        if not output.is_file() or output.stat().st_size < 36:
            raise RuntimeError("Compiler produced no valid-size AML")
        backup = original.with_suffix(".original.aml")
        if not backup.exists():
            shutil.copy2(original, backup)
        shutil.copy2(output, original)
        print(f"F900F AML updated: {original}; backup: {backup}")

def main():
    parser = argparse.ArgumentParser()
    inp = parser.add_mutually_exclusive_group(required=True)
    inp.add_argument("--dsl", type=pathlib.Path)
    inp.add_argument("--aml", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    if args.dsl:
        if not args.out:
            parser.error("--out is required with --dsl")
        args.out.write_text(patch(args.dsl.read_text(encoding="utf-8")), encoding="utf-8")
        print(args.out)
    else:
        update_aml(args.aml)

if __name__ == "__main__":
    main()
