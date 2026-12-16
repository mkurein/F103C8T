"""Build the local F103 Superloop pilot package from a trusted, just-built ELF."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

BASE = 0x08000000
SIZE = 65536
MAX_ELF = 32 * 1024 * 1024

def extract_elf(data):
    if not 52 <= len(data) <= MAX_ELF or data[:7] != b"\x7fELF\x01\x01\x01":
        raise ValueError("expected ELF32 little-endian v1")
    typ, machine, ver, entry, off, _, flags, ehsize, entsize, count, *_ = struct.unpack_from("<HHIIIIIHHHHHH", data, 16)
    if (typ, machine, ver, ehsize, entsize) != (2, 40, 1, 52, 32) or flags >> 24 != 5:
        raise ValueError("expected ARM EABI5 executable")
    if off < ehsize or not 1 <= count <= 64 or off + count * entsize > len(data):
        raise ValueError("invalid program header table")
    ranges = []
    for i in range(count):
        p_type, offset, vaddr, paddr, filesz, memsz, pflags, _ = struct.unpack_from("<8I", data, off + i * entsize)
        if p_type != 1:
            continue
        if filesz > memsz or offset > len(data) or filesz > len(data) - offset:
            raise ValueError("invalid PT_LOAD size/offset")
        if not filesz:
            continue  # RAM-only .bss/noinit/stack
        if paddr < BASE or paddr + filesz > BASE + SIZE:
            raise ValueError("file-backed PT_LOAD outside F103C8 flash")
        if vaddr not in range(BASE, BASE + SIZE) and not (0x20000000 <= vaddr < vaddr + memsz <= 0x20005000):
            raise ValueError("unexpected flash/RAM virtual address")
        if BASE <= vaddr < BASE + SIZE and (vaddr != paddr or vaddr + memsz > BASE + SIZE):
            raise ValueError("invalid flash mapping")
        ranges.append((paddr, paddr + filesz, offset, pflags))
    ranges.sort()
    if not ranges or ranges[0][0] != BASE or ranges[0][1] < BASE + 8:
        raise ValueError("missing vector table")
    image = bytearray(b"\xff" * (ranges[-1][1] - BASE))
    previous = BASE
    for start, end, offset, _ in ranges:
        if start < previous:
            raise ValueError("overlapping physical PT_LOAD ranges")
        image[start - BASE:end - BASE] = data[offset:offset + end - start]
        previous = end
    sp, reset = struct.unpack_from("<II", image)
    if not (0x20000000 < sp <= 0x20005000 and sp % 8 == 0 and reset == entry and reset & 1
            and any(a <= (reset & ~1) < b and fl & 1 for a, b, _, fl in ranges)):
        raise ValueError("invalid F103 Cortex-M vector table")
    return bytes(image)

def payload_version(image):
    versions = re.findall(rb"(?<![ -~])([A-Za-z0-9][A-Za-z0-9._+-]{0,79}) [A-Z][a-z]{2} [ 0-9][0-9] [0-9]{4} [0-9]{2}:[0-9]{2}:[0-9]{2} superloop\x00", image)
    if len(versions) != 1:
        raise ValueError("expected exactly one build/version banner with superloop suffix")
    return versions[0].decode("ascii")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", required=True, type=Path)
    parser.add_argument("--private-key", required=True, type=Path)
    parser.add_argument("--security-counter", required=True, type=int)
    parser.add_argument("--out", required=True, type=Path, help="new package directory (must not exist)")
    args = parser.parse_args()
    if not 0 <= args.security_counter <= 0xffffffff:
        parser.error("security counter must be a u32")
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec, utils

    key_path = args.private_key.resolve(strict=True)
    in_repo = subprocess.run(["git", "-C", str(key_path.parent), "rev-parse", "--is-inside-work-tree"], capture_output=True, check=False)
    if in_repo.returncode == 0:
        parser.error("use a signing key outside every Git repository")
    key = serialization.load_pem_private_key(key_path.read_bytes(), password=None)
    if not isinstance(key, ec.EllipticCurvePrivateKey) or not isinstance(key.curve, ec.SECP256R1):
        parser.error("use an ECDSA P-256 private key")
    elf = args.elf
    if elf.stat().st_size > MAX_ELF:
        parser.error("ELF too large")
    image = extract_elf(elf.read_bytes())
    version = payload_version(image)
    commit = subprocess.check_output(["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "HEAD"], text=True).strip()
    if not re.fullmatch("[0-9a-f]{40}", commit):
        parser.error("expected a full Git SHA-1")
    public = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    digest = lambda d: hashlib.sha256(d).hexdigest()
    manifest = dict(schema=1, target="stm32f103c8t6", variant="superloop", version=version,
                    git_commit=commit, security_counter=args.security_counter, key_id=digest(public),
                    flash_base=BASE, image_size=len(image), image_sha256=digest(image), flash_size=SIZE)
    raw_manifest = (json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode("ascii")
    der_sig = key.sign(raw_manifest, ec.ECDSA(hashes.SHA256()))
    key.public_key().verify(der_sig, raw_manifest, ec.ECDSA(hashes.SHA256()))
    r, s = utils.decode_dss_signature(der_sig)
    signature = r.to_bytes(32, "big") + s.to_bytes(32, "big")
    args.out.mkdir()
    for name, content in [("firmware.bin", image), ("manifest.sig", signature), ("manifest.json", raw_manifest)]:
        with (args.out / name).open("xb") as f:
            f.write(content)
    print(f"{version} {len(image)} bytes SHA256={digest(image)} key_id={digest(public)}")

if __name__ == "__main__":
    main()
