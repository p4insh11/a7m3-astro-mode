"""Host-only checker for the proposed E30 call record format."""
import argparse
from pathlib import Path

KINDS = {"GET", "SET", "DISABLE", "EXEC", "SAVE", "LAYOUT"}
STOCK = {"E30_BYTES_STOCK", "E30_ROOT_STOCK", "E30_SLOTS_STOCK"}


def check(lines):
    active, stock, entered = {}, set(), set()
    complete = 0
    errors = []
    lines = [line.strip() for line in lines if line.strip()]
    if not lines or lines[0] != "E30_BEGIN":
        errors.append("missing begin")
    if not lines or lines[-1] != "E30_END":
        errors.append("missing final end")
    for i, line in enumerate(lines, 1):
        fields = line.split()
        tag = fields[0]
        if tag.startswith("E30_STOP") or tag == "E30_LOST":
            errors.append(f"line {i}: {tag}")
        elif tag in STOCK:
            if active:
                errors.append(f"line {i}: stock verification before call drain")
            stock.add(tag)
        elif tag in {"E30_IN", "E30_OUT"}:
            count = 9 if tag == "E30_IN" else 6
            if len(fields) != count or fields[4] not in KINDS:
                errors.append(f"line {i}: invalid record")
                continue
            try:
                serial, tid, tick = map(lambda x: int(x, 16), fields[1:4])
                payload = [int(x, 16) for x in fields[5:]]
                if min([tid, serial]) <= 0 or any(not 0 <= x <= 0xffffffff for x in [serial, tid, tick, *payload]):
                    raise ValueError
            except ValueError:
                errors.append(f"line {i}: invalid number")
                continue
            ident = (tid, fields[4])
            if stock:
                errors.append(f"line {i}: call after stock verification")
            if tag == "E30_IN":
                if serial in entered:
                    errors.append(f"line {i}: duplicate call ID")
                else:
                    entered.add(serial)
                    active[serial] = ident, tick
            elif serial not in active or active[serial][0] != ident or tick < active[serial][1]:
                errors.append(f"line {i}: unmatched return")
            else:
                del active[serial]
                complete += 1
        elif tag in {"E30_BEGIN", "E30_END"}:
            if (tag == "E30_BEGIN" and i != 1) or (tag == "E30_END" and i != len(lines)):
                errors.append(f"line {i}: unexpected boundary")
    if active:
        errors.append("calls still in flight")
    if stock != STOCK:
        errors.append("missing stock verification")
    return complete, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    calls, errors = check(args.log.read_text().splitlines())
    print(f"paired calls: {calls}")
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
