"""Emit a verified M3 shell bootstrap on the host. This tool never connects."""
import argparse
import base64
import hashlib
from pathlib import Path
import secrets
import sys


def render(blob, expected, nonce=None):
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected or not blob.startswith(b"\x7fELF") or len(blob) > 16 * 1024:
        raise ValueError("ELF hash, format or size rejected")
    nonce = nonce or secrets.token_hex(8)
    if len(nonce) != 16 or any(character not in "0123456789abcdef" for character in nonce):
        raise ValueError("invalid staging nonce")
    return (Path(__file__).with_name("stage.sh").read_text()
            .replace("@@TAG@@", nonce)
            .replace("@@PAYLOAD@@", base64.b64encode(blob).decode("ascii"))
            .replace("@@HASH@@", digest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument("sha256_file", type=Path)
    args = parser.parse_args()
    try:
        expected, name = args.sha256_file.read_text().split()
        if name != args.elf.name:
            raise ValueError("manifest filename mismatch")
        sys.stdout.write(render(args.elf.read_bytes(), expected))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
