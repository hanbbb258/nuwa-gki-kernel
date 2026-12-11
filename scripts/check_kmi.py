#!/usr/bin/env python3
import sys

def load_symvers(path):
    syms = {}
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) >= 2:
                crc = int(parts[0], 16) & 0xffffffff
                name = parts[1]
                syms[name] = crc
    return syms

def main():
    if len(sys.argv) < 3:
        print("Usage: check_kmi.py <built_Module.symvers> <vendor_crcs.txt> [baseline_Module.symvers]")
        sys.exit(2)

    built = load_symvers(sys.argv[1])
    vendor = load_symvers(sys.argv[2])

    missing = []
    mismatched = []
    for sym, vcrc in vendor.items():
        if sym not in built:
            missing.append(sym)
        elif built[sym] != vcrc:
            mismatched.append((sym, vcrc, built[sym]))

    print(f"[Vendor .ko Check] Checked {len(vendor)} symbols: missing={len(missing)}, mismatched={len(mismatched)}")
    if missing:
        print("  First 10 missing:", missing[:10])
    if mismatched:
        print("  First 10 mismatched:", [(s, hex(a), hex(b)) for s, a, b in mismatched[:10]])

    base_diff = []
    if len(sys.argv) >= 4:
        base = load_symvers(sys.argv[3])
        for sym, bcrc in base.items():
            if sym not in built or built[sym] != bcrc:
                base_diff.append((sym, bcrc, built.get(sym)))
        print(f"[Baseline Symvers Check] Checked {len(base)} symbols: changed_or_missing={len(base_diff)}")
        if base_diff:
            print("  First 10 changed:", [(s, hex(a), hex(b) if b is not None else None) for s, a, b in base_diff[:10]])

    if missing or mismatched or base_diff:
        sys.exit(1)
    print("KMI CHECK PASSED: 0 mismatch, 0 missing!")

if __name__ == '__main__':
    main()
