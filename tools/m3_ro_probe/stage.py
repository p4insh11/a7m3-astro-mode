"""Emit a verified M3 shell bootstrap on the host. This tool never connects."""
import argparse
import base64
import hashlib
from pathlib import Path
import secrets
import sys


def render(blob, expected, nonce=None, *, compact=False):
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected or not blob.startswith(b"\x7fELF") or len(blob) > 16 * 1024:
        raise ValueError("ELF hash, format or size rejected")
    nonce = nonce or secrets.token_hex(8)
    if len(nonce) != 16 or any(character not in "0123456789abcdef" for character in nonce):
        raise ValueError("invalid staging nonce")
    encoded = base64.b64encode(blob).decode("ascii")
    width, limit = (1920, 2000) if compact else (448, 512)
    payload = "\n".join(
        f"printf '%s\\n' '{encoded[start:start + width]}' >>m3_ro_probe.b64"
        for start in range(0, len(encoded), width)
    )
    script = (Path(__file__).with_name("stage.sh").read_text()
              .replace("@@TAG@@", nonce)
              .replace("@@PAYLOAD@@", payload)
              .replace("@@HASH@@", digest))
    if any(len(line.encode("ascii")) + 1 > limit for line in script.splitlines()):
        raise ValueError(f"staging input line exceeds {limit} bytes including LF")
    return script


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("sha256_file", type=Path)
    parser.add_argument("--compact", action="store_true", help="use stdin lines up to 2000 bytes")
    args = parser.parse_args()
    try:
        expected, name = args.sha256_file.read_text().split()
        if name != args.elf.name:
            raise ValueError("manifest filename mismatch")
        sys.stdout.buffer.write(render(args.elf.read_bytes(), expected, compact=args.compact).encode("ascii"))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
