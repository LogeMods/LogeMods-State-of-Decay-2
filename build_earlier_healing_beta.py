#!/usr/bin/env python3
"""LogeMods Follower Earlier Healing 0.0.1 BETA — source-only builder.
PC Steam Update 38.2. No game files or executables distributed.
Builds a ZIP for Vortex from your own local game. Does not install it.
This changes only the native out-of-close-combat bandage threshold (50 -> 65).
Combat healing, carried-bandage consumption, and Heartland remain unverified.
"""
import argparse
import hashlib
import io
import struct
import zipfile
from pathlib import Path

DEFAULT = Path(r"C:\Program Files (x86)\Steam\steamapps\common\StateOfDecay2\StateOfDecay2\Content\Paks")
BASE = "pakchunk002700-WindowsNoEditor.pak"
SPEC = {
    "AI/Human/AITree_HumanFollowMode.uasset": (
        79391, 63372,
        "854b4a14a293debaaa7baed6cebc15c6e2f10c5e3df462609cc583b265a0d68f",
        "c0602919b2cbd5d58cb5e9681f6137ef894de9470d4e49d6e38d4de91b674469"),
    "AI/Human/Experiment/AITree_HumanRoot_Experimental.uasset": (
        287765, 227482,
        "b45b6b528cb6a6adaa5ab61b375d703af93f3ea5bc4d6885a84c65ad9bad84d0",
        "ff50982c3a0e1d0664b91ef01d30668a31a30d3747d0ebd813bed364e6a06d96"),
}
EXPECTED_PAK = "e732981b6c5d35f8c45a8381c682ea7e7cc1d444f301de058aede99e5c23dd6f"

def need(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def lz4_block(src, dst, limit):
    # Standard LZ4 block grammar with linked output history.
    # Format reference: https://github.com/lz4/lz4/blob/dev/doc/lz4_Block_format.md
    # SoD2 linked-history format cross-check:
    # https://github.com/Orohal/SoD2MapV/blob/2d29955fb7e70e1eb2e80e0cec817a21f8372ae8/app/Lz4Linked.cs
    i = 0
    def length(n):
        nonlocal i
        if n == 15:
            while True:
                need(i < len(src), "Truncated LZ4 length")
                x = src[i]
                i += 1
                n += x
                if x != 255:
                    break
        return n
    while i < len(src):
        token = src[i]
        i += 1
        literals = length(token >> 4)
        need(i + literals <= len(src) and len(dst) + literals <= limit, "Invalid literals")
        dst.extend(src[i:i+literals])
        i += literals
        if i == len(src):
            break
        need(i + 2 <= len(src), "Truncated LZ4 distance")
        distance = int.from_bytes(src[i:i+2], "little")
        i += 2
        count = length(token & 15) + 4
        need(0 < distance <= len(dst) and len(dst) + count <= limit, "Invalid match")
        for _ in range(count):
            dst.append(dst[-distance])
    need(len(dst) == limit, "Unexpected block length")

def extract_and_patch(base):
    out = {}
    with base.open("rb") as f:
        f.seek(-44, 2)
        magic, version, offset, size, digest = struct.unpack("<IIQQ20s", f.read(44))
        need(magic == 0x5a6f12e1 and version == 0x10003 and size < 2000000,
             "Unsupported game PAK version")
        f.seek(offset)
        idx = f.read(size)
        need(hashlib.sha1(idx).digest() == digest and digest.hex() == "3ed9bbe6ac243e13c44c4eafcf74c0a341386b3d", "Unknown game build; no output")
        r = io.BytesIO(idx)
        def number(fmt):
            return struct.unpack("<" + fmt, r.read(struct.calcsize("<" + fmt)))[0]
        def string():
            n = number("i")
            need(0 < abs(n) < 4096, "Invalid path length")
            return r.read(n if n > 0 else -n*2).decode("utf8" if n > 0 else "utf-16le").rstrip("\0")
        need(string() == "../../../StateOfDecay2/Content/", "Wrong mount")
        count = number("i")
        need(0 < count < 10000, "Invalid index count")
        for _ in range(count):
            name = string()
            pos, compressed, length, method = number("q"), number("q"), number("q"), number("I")
            checksum = r.read(20)
            blocks = []
            if method:
                n = number("i")
                need(0 < n < 10000, "Invalid block count")
                blocks = [(number("q"), number("q")) for _ in range(n)]
            flags, block_size = number("B"), number("I")
            if name not in SPEC:
                continue
            expected_len, byte_offset, old_hash, new_hash = SPEC[name]
            need(flags == 0 and method == 259 and length == expected_len and 0 < block_size <= 65536, "Unsupported target entry")
            data, packed = bytearray(), bytearray()
            for a, b in blocks:
                need(0 <= a < b <= offset, "Invalid block location")
                f.seek(a)
                block = f.read(b-a)
                need(len(block) == b-a, "Truncated block")
                packed.extend(block)
                lz4_block(block, data, min(len(data)+block_size, length))
            need(len(packed) == compressed and hashlib.sha1(packed).digest() == checksum, "Payload checksum mismatch")
            need(sha(data) == old_hash and data[byte_offset] == 72, "Original asset does not match")
            data[byte_offset] = 130
            need(sha(data) == new_hash, "Patch verification failed")
            out["StateOfDecay2/Content/" + name] = bytes(data)
        need(r.tell() == len(idx) and len(out) == 2, "Incomplete original index")
    return out

def make_pak(files):
    def st(t):
        b = t.encode() + b"\0"
        return struct.pack("<i", len(b)) + b
    def entry(offset, data):
        return struct.pack("<qqqI20sBI", offset, len(data), len(data), 0,
                           hashlib.sha1(data).digest(), 0, 0)
    payload = bytearray()
    index = bytearray(st("../../../") + struct.pack("<i", len(files)))
    for name, data in sorted(files.items()):
        index += st(name) + entry(len(payload), data)
        payload += entry(0, data) + data
    payload += index + struct.pack("<IIqq20s", 0x5a6f12e1, 3, len(payload),
                                   len(index), hashlib.sha1(index).digest())
    need(sha(payload) == EXPECTED_PAK, "Unexpected output hash; no output")
    return payload

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paks", type=Path, default=DEFAULT, help="Local game Content/Paks directory")
    parser.add_argument("--output", type=Path, default=Path("LogeMods_Follower_Earlier_Healing_0.0.1_BETA.zip"))
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Output already exists; choose a different filename")
    pak = make_pak(extract_and_patch(args.paks / BASE))
    with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("LogeMods_Follower_Earlier_Bandage_PRIVATE_TEST_P.pak", pak)
    with zipfile.ZipFile(args.output) as z:
        need(z.testzip() is None and sha(z.read("LogeMods_Follower_Earlier_Bandage_PRIVATE_TEST_P.pak")) == EXPECTED_PAK, "ZIP verification failed")
    print("Verified local Vortex ZIP:", args.output.resolve())
    print("Disable Companion AI Plus and conflicting AI mods before testing; back up your saves.")

if __name__ == "__main__":
    main()

