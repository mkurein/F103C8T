"""Verify the Rust CLI against a separate temporary package for each case."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, utils

p = argparse.ArgumentParser(description=__doc__)
for name in ("studio", "package", "trusted-key", "private-key"):
    p.add_argument("--" + name, required=True, type=Path)
args = p.parse_args()
key = serialization.load_pem_private_key(args.private_key.read_bytes(), None)

def changed_manifest(folder, resigner=True, **values):
    path = folder / "manifest.json"
    data = dict(json.loads(path.read_bytes()), **values)
    raw = (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    path.write_bytes(raw)
    if resigner:
        r, s = utils.decode_dss_signature(key.sign(raw, ec.ECDSA(hashes.SHA256())))
        (folder / "manifest.sig").write_bytes(r.to_bytes(32, "big") + s.to_bytes(32, "big"))

def cli(name, folder, key_path, expected, needle):
    result = subprocess.run([args.studio.resolve(), "--verify-fw-package", folder, "--trusted-key", key_path],
                            capture_output=True, text=True, timeout=15)
    report = result.stdout + result.stderr
    assert result.returncode == expected and needle in report, (name, result.returncode, report)
    print("PASS", name)

with TemporaryDirectory(prefix="f103-pilot-cli-") as work:
    root = Path(work)
    other = root / "other.sec1"
    other.write_bytes(ec.generate_private_key(ec.SECP256R1()).public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
    cli("original package", args.package, args.trusted_key, 0, "Flash/device/rollback NOT checked")
    cli("wrong trust anchor", args.package, other, 1, "invalid for trusted key")

    for name, values, needle in [
        ("wrong target", {"target": "stm32f411ce"}, "unsupported schema"),
        ("wrong variant", {"variant": "rtos"}, "unsupported schema"),
        ("wrong schema", {"schema": 2}, "unsupported schema"),
        ("wrong signed key id", {"key_id": "0" * 64}, "key_id does not match"),
        ("wrong flash range", {"flash_base": 134217730}, "invalid F103C8 flash"),
        ("unknown manifest field", {"extra": True}, "manifest format"),
    ]:
        folder = root / name
        shutil.copytree(args.package, folder)
        changed_manifest(folder, **values)
        cli(name, folder, args.trusted_key, 1, needle)

    folder = root / "tampered"
    shutil.copytree(args.package, folder)
    image = folder / "firmware.bin"
    good = image.read_bytes()
    image.write_bytes(good[:-1] + bytes([good[-1] ^ 1]))
    cli("changed image", folder, args.trusted_key, 1, "differs from signed manifest")
    image.write_bytes(good[:-1])
    cli("truncated image", folder, args.trusted_key, 1, "differs from signed manifest")
    image.write_bytes(good)
    counter = json.loads((folder / "manifest.json").read_bytes())["security_counter"]
    changed_manifest(folder, resigner=False, security_counter=counter + 1)  # really different bytes
    cli("changed manifest bytes", folder, args.trusted_key, 1, "invalid for trusted key")
    (folder / "manifest.sig").write_bytes(b"\0" * 63)
    cli("wrong signature format", folder, args.trusted_key, 1, "raw P-256")
    key_in_package = folder / "key.sec1"
    shutil.copyfile(args.trusted_key, key_in_package)
    cli("untrusted key inside package", folder, key_in_package, 1, "outside the package")
