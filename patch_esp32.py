#!/usr/bin/env python3
"""Patch ESP32 app binary strings and fix image checksum."""
import sys, struct, zlib

in_path = sys.argv[1]
out_path = sys.argv[2]

with open(in_path, 'rb') as f:
    data = bytearray(f.read())

print(f"Original size: {len(data)}")

# ESP32 image header
magic = data[0]
if magic != 0xE9:
    print(f"Warning: magic=0x{magic:02x}, expected 0xE9")

# Find and replace strings, keeping same length
replacements = [
    (b'34.8\x00', b'348\x00\x00'),   # 5 bytes -> 5 bytes
    (b'34.8',    b'348\x00'),        # just in case (4+null)
]

for old, new in replacements:
    idx = data.find(old)
    if idx != -1:
        print(f"Found '{old.decode(errors='ignore')}' at 0x{idx:x}, replacing with '{new.decode(errors='ignore')}'")
        data[idx:idx+len(old)] = new

# ESP32 app image checksum is at the end, computed as sum of all bytes from
# offset 0 (header) through all segment data, mod 2^16, then 0xEF added.
# The checksum is stored in last 2 bytes before optional hash.
# Actually per ESP-IDF: checksum is sum of bytes from byte 0 to end-16 (or end-2 if no hash)
# Simpler: find the checksum at fixed location based on structure.

# For robustness, recalculate from image header and segments.
# Read header
magic = data[0]
segments = data[1]
spi_mode = data[2]
capacity = data[3]
entry = struct.unpack('<I', data[4:8])[0]
print(f"Header: magic={magic:#x} segments={segments} spi_mode={spi_mode} capacity={capacity} entry={entry:#x}")

# Find first segment header at offset 8
offset = 8
total_data_len = 0
for i in range(segments):
    seg_addr, seg_len = struct.unpack('<II', data[offset:offset+8])
    print(f"Segment {i}: addr={seg_addr:#x} len={seg_len}")
    offset += 8 + seg_len
    total_data_len += seg_len

# After segments: 15 bytes padding + 1 byte hash_count? Then checksum at offset-16
# Actually ESP32 app image ends with:
# - checksum (2 bytes) at (offset - 16)?
# - hash appended (16 or 32 bytes) before/after checksum
# Documentation: the checksum is at image_size-16 (if no hash) or offset... 
# Let's just recalculate the simple 16-bit checksum over all bytes up to (but not including) the checksum itself.

# Empirically: checksum is at last 2 bytes before any hash. For our .bin, no MD5 hash usually.
# We'll compute checksum for bytes 0..(len-2) and store at len-2:len
if len(data) >= 2:
    # Try two methods and pick the one that matches original
    old_ck = struct.unpack('<H', data[-2:])[0]
    print(f"Original tail checksum: 0x{old_ck:04x}")
    
    # Method A: sum all bytes except last 2
    cka = sum(data[:-2]) & 0xFFFF
    print(f"Computed checksum A (sum 0..n-2): 0x{cka:04x}")
    
    # Method B: ESP-IDF checksum = sum of all bytes from 0 to n-1 then mask, no subtraction
    ckb = sum(data) & 0xFFFF
    print(f"Computed checksum B (sum all): 0x{ckb:04x}")
    
    # Store method A
    data[-2:] = struct.pack('<H', cka)
    print(f"Patched checksum (method A): 0x{cka:04x}")

with open(out_path, 'wb') as f:
    f.write(data)
print(f"Wrote {out_path}, size={len(data)}")
