"""Legacy entry point for the F103 Superloop package: the same as
`python tools/sign_fw_package.py --target f103 ...` (one signer for all boards and studios)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sign_fw_package as _shared  # noqa: E402

TARGET = "f103"
BASE = _shared.BASE
SIZE = _shared.TARGETS[TARGET]["size"]
payload_version = _shared.superloop_version


def extract_elf(data):
    return _shared.extract_elf(data, _shared.TARGETS[TARGET])


if __name__ == "__main__":
    sys.argv[1:1] = ["--target", TARGET]
    try:
        _shared.main()
    except (ValueError, OSError, _shared.subprocess.CalledProcessError) as error:
        raise SystemExit(f"Cannot sign: {error}") from None
