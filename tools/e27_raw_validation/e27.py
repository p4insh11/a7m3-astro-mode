"""Offline E27 planning, blind analysis and evidence review."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import re
import struct
import sys


GROUPS = {"A": "stock", "B": "on", "C": "off"}
FIXED = dict(exposure_mode="M", shutter="mechanical", drive="single",
             raw="uncompressed", lenr="OFF", silent="OFF")
MATCH = tuple(FIXED) + ("iso", "aperture", "focus", "body", "lens", "scene", "slot")
RECORD = MATCH + (
    "temperature", "measured_s", "timing_method", "exif_s", "epoch",
    "signature", "request", "receipt", "write_complete", "playback", "sha256",
)
GATES = ("e25", "e26_observation", "e26_rtos", "owner_authorization",
         "on_receipt", "off_receipt", "ordinary_playback", "display_matrix", "restored")


def plan(seed, durations):
    """Create the private key and a shuffled, group-free manifest."""
    durations = sorted(set(durations))
    if not durations or set(durations) - {30, 31}:
        raise ValueError("choose 30 s and/or 31 s BULB buckets")
    rng = random.Random(seed)
    private = []
    for group, setting in GROUPS.items():
        sequence = 0
        for mode, seconds in [("bulb", s) for s in durations] + [("ordinary", 30)]:
            for _ in range(4):
                sequence += 1
                blind_id = f"{rng.getrandbits(128):032x}"
                private.append(dict.fromkeys(RECORD, None) | dict(
                    group=group, setting=setting, sequence=sequence, mode=mode,
                    bucket_s=seconds, id=blind_id, iso=100, **FIXED))
    public = [{"id": row["id"], "sha256": None}
              for row in sorted(private, key=lambda row: row["id"])]
    return private, public


def display_matrix():
    return [
        dict(bulb=bulb, display=display, activity=activity, status=None, ref=None)
        for bulb in ("off", "on")
        for display in ("OFF", "Mode 1 MED", "Mode 1 HIGH", "Mode 2 MED", "Mode 2 HIGH")
        for activity in ("ordinary and playback", "bulb and playback", "focus magnification",
                         "LCD to EVF and return")
    ]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sample(path):
    """Read integer codes or uncompressed 16-bit TIFF strip payloads."""
    payload = path.read_bytes()
    frame = json.loads(payload)
    width, height = frame["width"], frame["height"]
    if any(type(n) is not int or n < 2 for n in (width, height)):
        raise ValueError("invalid dimensions")
    source_hash = digest(payload)
    if "strips" in frame:
        endian = {"little": "<", "big": ">"}[frame["byte_order"]]
        strips = [bytes.fromhex(strip) for strip in frame["strips"]]
        if any(len(strip) % (2 * width) or not strip for strip in strips):
            raise ValueError("strip must contain whole rows")
        codes = [value for strip in strips
                 for (value,) in struct.iter_unpack(endian + "H", strip)]
    else:
        codes = frame["codes"]
    if len(codes) != width * height or any(
        type(code) is not int or not 0 <= code <= 65535 for code in codes
    ):
        raise ValueError("invalid code count or value")
    return source_hash, frame, codes


def stats(codes, black, white):
    mods = [0] * 4
    gcd = saturated = below_black = above_white = 0
    first = codes[0]
    for code in codes:
        mods[code % 4] += 1
        gcd = math.gcd(gcd, code - first)
        saturated += code >= white
        below_black += code < black
        above_white += code > white
    return dict(n=len(codes), mod4=mods, gcd=gcd, saturated=saturated,
                below_black=below_black, above_white=above_white,
                minimum=min(codes), maximum=max(codes))


def analyze(path, rois):
    """Analyze every ROI in absolute sensor coordinates and in all four phases."""
    sha256, frame, codes = sample(path)
    width, height = frame["width"], frame["height"]
    bits, black, white = (frame[name] for name in ("bits", "black", "white"))
    if type(bits) is not int or not 1 <= bits <= 16:
        raise ValueError("invalid BitsPerSample")
    if any(type(n) is not int for n in (black, white)) or not 0 <= black < white <= 65535:
        raise ValueError("invalid black/white levels")
    if not rois:
        raise ValueError("at least one fixed ROI required")
    regions = []
    for x, y, w, h in rois:
        if min(x, y) < 0 or min(w, h) < 2 or x + w > width or y + h > height:
            raise ValueError("ROI outside frame or missing a Bayer phase")
        phases = [[] for _ in range(4)]
        for row in range(y, y + h):
            for col in range(x, x + w):
                phases[(row % 2) * 2 + col % 2].append(codes[row * width + col])
        regions.append(dict(roi=[x, y, w, h],
                            total=stats([v for phase in phases for v in phase], black, white),
                            phases=[stats(phase, black, white) for phase in phases]))
    return dict(sha256=sha256, shape=[width, height], bits=bits, black=black,
                white=white, full=stats(codes, black, white), regions=regions)


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def unique_ids(rows):
    ids = [row["id"] for row in rows]
    if (any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{32}", value)
            for value in ids) or len(set(ids)) != len(ids)):
        raise ValueError("invalid or duplicate blind ID")
    return ids


def blind(manifest, directory, rois):
    """Read only public IDs and digests. Return a group-free report."""
    unique_ids(manifest)
    report = []
    for entry in manifest:
        blind_id = entry["id"]
        try:
            result = analyze(directory / (blind_id + ".json"), rois)
        except FileNotFoundError:
            report.append(dict(id=blind_id, status="unconfirmed", reason="missing sample"))
            continue
        except (ValueError, KeyError, TypeError) as exc:
            report.append(dict(id=blind_id, status="fail", reason=str(exc)))
            continue
        if not valid_hash(entry.get("sha256")):
            result.update(status="unconfirmed", reason="missing or invalid manifest hash")
        elif result["sha256"] != entry["sha256"]:
            result.update(status="fail", reason="manifest hash mismatch")
        else:
            result.update(status="ok")
        report.append(dict(id=blind_id, **result))
    return report


def precision(result):
    if not result["regions"]:
        return None
    regions = [s for r in result["regions"] for s in [r["total"], *r["phases"]]]
    if any(s["gcd"] == 0 or 10 * s["saturated"] >= 9 * s["n"] for s in regions):
        return None
    full = result["full"]
    if full["mod4"][0] == full["n"] and all(s["gcd"] == 4 for s in regions):
        return 12
    if all(s["gcd"] == 1 and s["mod4"][0] < s["n"] for s in regions):
        return 14
    return "other"


def missing(value):
    return value is None or value == ""


def review(records, report, config):
    """Join the frozen blind report to the private capture log."""
    private_ids = set(unique_ids(records))
    report_ids = set(unique_ids(report))
    if report_ids - private_ids:
        raise ValueError("blind report contains unknown IDs")
    by_id = {row["id"]: row for row in report}
    expected = {("ordinary", config.get("ordinary_s", 30))}
    expected.update(("bulb", seconds) for seconds in config["bulb_s"])
    tolerance = config.get("duration_tolerance_s", 0.49)
    temp_span = config["max_temperature_span"]
    if not 0 <= tolerance < 0.5 or not math.isfinite(temp_span) or temp_span < 0:
        raise ValueError("invalid matching tolerance")
    if not config["bulb_s"] or set(config["bulb_s"]) - {30, 31}:
        raise ValueError("choose 30 s and/or 31 s BULB buckets")
    issues = []
    hashes = [row.get("sha256") for row in records if valid_hash(row.get("sha256"))]
    if len(hashes) != len(set(hashes)):
        issues.append(dict(status="unconfirmed", reason="sample hash reused in capture matrix"))
    decisions = []
    seen = set()
    for row in records:
        group, mode, bucket = (row[key] for key in ("group", "mode", "bucket_s"))
        sequence = row["sequence"]
        if (group not in GROUPS or row["setting"] != GROUPS[group]
                or (mode, bucket) not in expected
                or type(sequence) is not int or sequence < 1 or (group, sequence) in seen):
            raise ValueError("invalid matrix row or duplicate group sequence")
        seen.add((group, sequence))
        result = by_id.get(row["id"], {})
        decision = dict(id=row["id"], group=group, mode=mode, bucket_s=bucket,
                        raw=result, status="pass", reason="expected code precision")
        required = [key for key in RECORD if group != "A" or key not in ("request", "receipt")]
        wanted = 12 if mode == "bulb" and group in ("A", "C") else 14
        measured = row.get("measured_s")
        if result.get("status") == "fail":
            decision.update(status="fail", reason=result["reason"])
        elif row.get("playback") is False or row.get("write_complete") is False:
            decision.update(status="fail", reason="capture or playback failure")
        elif result.get("sha256") and valid_hash(row.get("sha256")) and result["sha256"] != row["sha256"]:
            decision.update(status="fail", reason="private record hash mismatch")
        elif any(missing(row.get(key)) for key in required) or not valid_hash(row.get("sha256")):
            decision.update(status="unconfirmed", reason="capture record incomplete")
        elif (not isinstance(measured, (int, float)) or not math.isfinite(measured)
              or abs(measured - bucket) > tolerance or any(row.get(k) != v for k, v in FIXED.items())
              or row["iso"] != 100 or row["write_complete"] is not True or row["playback"] is not True):
            decision.update(status="unconfirmed", reason="exposure or fixed conditions unmatched")
        elif result.get("status") != "ok":
            decision.update(status="unconfirmed", reason=result.get("reason", "missing blind report"))
        else:
            actual = precision(result)
            decision["precision"] = actual
            white = {12: 16380, 14: 16383}.get(actual)
            if actual is None:
                decision.update(status="unconfirmed", reason="constant or nearly saturated ROI")
            elif actual in (12, 14) and (result["bits"] != actual or result["white"] != white):
                decision.update(status="unconfirmed", reason="tags and code precision disagree")
            elif actual != wanted:
                decision.update(status="candidate_failure", reason="codes violate expected precision")
        decisions.append(decision)

    rows = {row["id"]: row for row in records}
    signatures = {group: {row.get("signature") for row in records
                          if row["group"] == group and row.get("signature")}
                  for group in GROUPS}
    epoch = {row.get("epoch") for row in records if row.get("epoch")}
    session_matched = (len(epoch) == 1 and len(signatures["A"]) == 1
                       and signatures["A"] == signatures["C"] and len(signatures["B"]) == 1
                       and signatures["A"] != signatures["B"])
    if not session_matched:
        issues.append(dict(status="unconfirmed", reason="epoch or signature relationship unresolved"))
    for mode, bucket in sorted(expected):
        batch = [d for d in decisions if (d["mode"], d["bucket_s"]) == (mode, bucket)]
        usable = [d for d in batch if d["status"] in ("pass", "candidate_failure")]
        temperatures = [rows[d["id"]]["temperature"] for d in usable]
        descriptors = {
            (tuple(rows[d["id"]][key] for key in MATCH), tuple(d["raw"]["shape"]),
             d["raw"]["black"], tuple(tuple(r["roi"]) for r in d["raw"]["regions"]))
            for d in usable
        }
        matched = (session_matched and len(descriptors) == 1
                   and all(type(t) in (int, float) and math.isfinite(t) for t in temperatures)
                   and max(temperatures) - min(temperatures) <= temp_span
                   and all(any(d["group"] == group for d in usable) for group in GROUPS))
        for d in usable:
            if not matched:
                d.update(status="unconfirmed", reason="no matched A/B/C batch")
            elif d["status"] == "candidate_failure":
                d["status"] = "fail"
        for group in GROUPS:
            passing = [d for d in batch if d["group"] == group and d["status"] == "pass"]
            if len({d["raw"]["sha256"] for d in passing}) < 4:
                issues.append(dict(status="unconfirmed", group=group, mode=mode,
                                   bucket_s=bucket, reason="fewer than four distinct qualifying frames"))
    evidence = config.get("evidence", {})
    for gate in GATES:
        item = evidence.get(gate, {})
        verdict = item.get("status")
        if verdict != "pass" or not item.get("ref"):
            issues.append(dict(status="fail" if verdict == "fail" else "unconfirmed",
                               reason=gate, ref=item.get("ref")))
    scope = config.get("scope", "synthetic")
    if scope not in ("synthetic", "capture"):
        raise ValueError("invalid evidence scope")
    statuses = {d["status"] for d in decisions + issues}
    verdict = "fail" if "fail" in statuses else "unconfirmed" if statuses - {"pass"} else "pass"
    return dict(scope=scope, verdict=verdict, decisions=decisions, issues=issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    planner = commands.add_parser("plan")
    planner.add_argument("--seed", required=True)
    planner.add_argument("--bulb-s", type=int, choices=(30, 31), nargs="+", required=True)
    planner.add_argument("--public", type=Path, required=True)
    planner.add_argument("--csv", action="store_true")
    commands.add_parser("display-matrix")
    analyzer = commands.add_parser("blind")
    analyzer.add_argument("manifest", type=Path)
    analyzer.add_argument("samples", type=Path)
    analyzer.add_argument("rois", type=Path)
    judge = commands.add_parser("review")
    judge.add_argument("records", type=Path)
    judge.add_argument("report", type=Path)
    judge.add_argument("config", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        private, public = plan(args.seed, args.bulb_s)
        with args.public.open("x", encoding="utf-8") as stream:
            json.dump(public, stream, indent=2)
        if args.csv:
            fields = list(private[0]) + ["bits", "black", "white", "mod4", "gcd", "verdict"]
            writer = csv.DictWriter(sys.stdout, fieldnames=fields)
            writer.writeheader()
            writer.writerows(private)
            return
        output = private
    elif args.command == "display-matrix":
        output = display_matrix()
    elif args.command == "blind":
        output = blind(load_json(args.manifest), args.samples, load_json(args.rois))
    else:
        output = review(load_json(args.records), load_json(args.report), load_json(args.config))
    json.dump(output, sys.stdout, indent=2, allow_nan=False)
    print()


if __name__ == "__main__":
    main()
