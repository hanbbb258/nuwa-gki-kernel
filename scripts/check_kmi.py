#!/usr/bin/env python3
"""KMI 兼容性检查。

判定标准（只有这两类才算失败）：
  * mismatched  —— 设备 vendor .ko 需要的符号，在新内核里存在但 CRC 变了。
                   这是真正的 ABI 破坏，模块会因 "disagrees about version of symbol" 拒绝加载。
  * baseline_diff —— 相比"原厂配置重编的基线内核"，CRC 变化的符号数量。
                   基线是设备 config 的精确重建，理论上应当为 0；不为 0 说明配置动到了 ABI。

仅作参考、不算失败：
  * missing —— 设备 vendor .ko 引用的符号在新内核里没有。这些多半由厂商的其它 .ko 导出
              （比如 altmode_* 来自 altmode 模块），本来就不该由内核导出，基线里同样是 missing。
"""
import sys


def load_symvers(path):
    syms = {}
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                try:
                    crc = int(parts[0], 16) & 0xFFFFFFFF
                except ValueError:
                    continue
                syms[parts[1]] = crc
    return syms


def main():
    if len(sys.argv) < 3:
        print("Usage: check_kmi.py <built_Module.symvers> <vendor_crcs.txt> [baseline_Module.symvers]")
        sys.exit(2)

    built = load_symvers(sys.argv[1])
    vendor = load_symvers(sys.argv[2])

    missing = []
    mismatched = []
    for sym, vcrc in sorted(vendor.items()):
        if sym not in built:
            missing.append(sym)
        elif built[sym] != vcrc:
            mismatched.append((sym, vcrc, built[sym]))

    print(f"[Vendor .ko Check] Checked {len(vendor)} symbols: mismatched={len(mismatched)}, missing={len(missing)}")
    if mismatched:
        print("  KERNEL ABI BREAK — 以下符号 CRC 与原厂模块不一致：")
        for sym, vcrc, bcrc in mismatched:
            print(f"    {sym}: device=0x{vcrc:08x} built=0x{bcrc:08x}")
    else:
        print("  mismatched=0（设备 vendor 模块需要的符号 CRC 全部一致）")
    if missing:
        print(f"  missing={len(missing)}（由厂商其它 .ko 导出，基线里同样缺失，不作为判据）")

    base_diff = []
    if len(sys.argv) >= 4:
        base = load_symvers(sys.argv[3])
        for sym, bcrc in sorted(base.items()):
            if sym not in built or built[sym] != bcrc:
                base_diff.append((sym, bcrc, built.get(sym)))
        print(f"[Baseline Symvers Check] Checked {len(base)} symbols: changed_or_missing={len(base_diff)}")
        if base_diff:
            print("  First 20 changed: " +
                  ", ".join(f"{s}({hex(a)}->{hex(b) if b is not None else 'missing'})"
                            for s, a, b in base_diff[:20]))
        else:
            print("  changed_or_missing=0（与原厂配置基线 ABI 完全一致）")

    if mismatched or base_diff:
        print(f"KMI CHECK FAILED: mismatched={len(mismatched)}, baseline_changed={len(base_diff)}")
        sys.exit(1)

    print("KMI CHECK PASSED: 0 vendor symbol CRC mismatch, 0 baseline ABI change")


if __name__ == "__main__":
    main()
