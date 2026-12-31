#!/usr/bin/env python3
"""LogeMods Follower Earlier Healing 0.0.2 (75) BETA — source-only builder.
PC Steam Update 38.2. No game files or executables distributed.
Builds a ZIP for Vortex from your own local game. Does not install it.
This changes only the native out-of-close-combat bandage threshold (50 -> 75).
Combat healing, injury/trauma handling, carried-bandage consumption, and Heartland remain unverified.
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
        "618c00ae7ded8d829ff63c1ebe15a63cbe60b0520a869f8c30c0e0704a2f322d"),
    "AI/Human/Experiment/AITree_HumanRoot_Experimental.uasset": (
        287765, 227482,
        "b45b6b528cb6a6adaa5ab61b375d703af93f3ea5bc4d6885a84c65ad9bad84d0",
        "7d0d2885d15264da5d563f66cc884b3d71a842e92c0e72177243df66775892e9"),
}
EXPECTED_PAK = "e8e59775894d8487e706c9f1ca12ed28a42beac118f4f0fb47108769850b1587"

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
            need(sha(data) == old_hash and struct.unpack_from("<f", data, byte_offset - 2)[0] == 50.0, "Original asset does not match")
            struct.pack_into("<f", data, byte_offset - 2, 75.0)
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
    parser.add_argument("--output", type=Path, default=Path("LogeMods_Follower_Earlier_Healing_75_0.0.2_BETA.zip"))
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Output already exists; choose a different filename")
    pak = make_pak(extract_and_patch(args.paks / BASE))
    with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("LogeMods_Follower_Earlier_Healing_75_P.pak", pak)
    with zipfile.ZipFile(args.output) as z:
        need(z.testzip() is None and sha(z.read("LogeMods_Follower_Earlier_Healing_75_P.pak")) == EXPECTED_PAK, "ZIP verification failed")
    print("Verified local Vortex ZIP:", args.output.resolve())
    print("Disable the 65-health beta, Companion AI Plus and conflicting AI mods before testing; back up your saves.")

if __name__ == "__main__":
    main()

