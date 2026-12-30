#!/usr/bin/env python3
"""Local Lim28 A/B/A analysis and private sample mapping."""
import argparse
import csv
import hashlib
import hmac
import json
import math
import re
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

from metrics import mosaic_metrics, photometry


GROUPS = ("A", "B", "A_restore")
EXPOSURES = (4.0, 3.2, 30.0)
SCENES = ("dark", "star")
FIELDS = ("sample_id", "sha256", "path", "pair_id", "group", "scene", "exposure_s",
          "temperature_c", "slot", "volume_generation", "iso", "drive", "raw_mode",
          "bits", "lenr", "r4", "s3", "readout", "optics", "probe_ref", "stars",
          "dark_id", "decision", "notes")
FIXED = dict(iso="100", drive="single", raw_mode="uncompressed", bits="14",
             lenr="off", r4="off", s3="off")
GATES = ("same_frame_probe", "restoration", "raw_precision", "calibration",
         "spatial_review", "registered_stars", "capture_controls")


def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not set(FIELDS).issubset(reader.fieldnames):
            raise ValueError("CSV is missing required columns; use the template")
        rows = list(reader)
    if not rows or any(None in row or any(row[key] is None for key in FIELDS) for row in rows):
        raise ValueError("empty CSV or malformed record")
    return rows


def dump(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def read_json(path):
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def templates(output, repeats):
    output.mkdir()
    with (output / "capture.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        for group in GROUPS:
            for exposure in EXPOSURES:
                for scene in SCENES:
                    for repeat in range(1, repeats+1):
                        writer.writerow(dict(pair_id=f"{scene}-{exposure:g}-{repeat:02d}",
                                             group=group, scene=scene, exposure_s=exposure,
                                             decision="unconfirmed", **FIXED))
    dump(output / "review.json", dict(min_pairs=repeats, min_centers=None,
         min_stock_equal=None, min_b_change=None, max_restore_difference=None,
         max_temperature_difference=None,
         exposures={f"{e:g}": {gate: {"status": "unconfirmed", "ref": ""}
                                for gate in GATES} for e in EXPOSURES}))
    lines = ["# Lim28 A/B/A 采集记录", "",
             "运行 ID ____  4.03 指纹 ____  对时及误差 ____  停止/被拒记录 ____", "",
             "每格填写配对 ID、匿名样本 ID、SHA-256、温度、物理卡槽/卷代际、探针引用、判定。",
             "", "| 曝光 | 场景 | A stock | B Lim28=1（暂缓） | 恢复 A |",
             "|---|---|---|---|---|"]
    for exposure in EXPOSURES:
        for scene in SCENES:
            lines.append(f"| {exposure:g} s | {scene} | ____ | ____ | ____ |")
    lines += ["", "固定 ISO 100 / 单张 / 未压缩 14-bit / LENR、R4、S3 关闭。",
              "记录快门/读出、光学、平场及配准参考。", "",
              "分别记录源/副本、邻字节、帧/任务、DFE/HEAD、对时、恢复与审批引用。",
              "权限被拒时记录阶段、接口类别、原因。当前写入拒绝继续有效。"]
    (output / "capture.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def load_raw(path):
    if path.suffix.lower() == ".npz":
        with np.load(path, allow_pickle=False) as data:
            image = data["codes"]
            cfa = data["cfa"].tolist()
            black = data["black"].tolist()
            white = data["white"].item()
            bit_tag = data["bits"].item() if "bits" in data else None
        source = "synthetic"
    elif path.suffix.lower() in (".arw", ".raw"):
        import rawpy
        with rawpy.imread(str(path)) as raw:
            image = raw.raw_image_visible.copy()
            if raw.raw_pattern is None or raw.raw_pattern.shape != (2, 2):
                raise ValueError("expected Bayer mosaic")
            indices = raw.raw_colors_visible[:2, :2]
            cfa = [[chr(raw.color_desc[c]) for c in row] for row in indices]
            black = [[raw.black_level_per_channel[c] for c in row] for row in indices]
            white = raw.white_level
        bit_tag = None
        source = "libraw"
    else:
        raise ValueError("expected .arw, LibRaw-supported .raw, or synthetic .npz")
    if (image.ndim != 2 or min(image.shape) < 12 or image.dtype.kind not in "iu"
            or image.min() < 0 or image.max() > 65535
            or np.shape(cfa) != (2, 2) or sorted(sum(cfa, [])) != ["B", "G", "G", "R"]
            or cfa[0][0] == cfa[0][1] or cfa[0][0] == cfa[1][0]
            or cfa[1][1] == cfa[0][1] or cfa[1][1] == cfa[1][0]
            or np.shape(black) != (2, 2) or np.asarray(black).dtype.kind not in "iu"
            or not isinstance(white, int) or not 0 < white <= 65535
            or not np.all((np.asarray(black) >= 0) & (np.asarray(black) < white))
            or (bit_tag is not None and (not isinstance(bit_tag, int) or not 1 <= bit_tag <= 16))):
        raise ValueError("invalid Bayer codes or level metadata")
    meta = dict(shape=list(image.shape), cfa=cfa, black=black, white=white,
                bit_tag=bit_tag, decoder_code_bits=int(int(image.max()).bit_length()),
                container_dtype=str(image.dtype), source=source)
    return image, meta


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def blind_id(seed, digest):
    return hmac.new(seed.encode(), digest.encode("ascii"), hashlib.sha256).hexdigest()[:24]


def path_for(base, row):
    return (base / row["path"]).resolve()


def prepared_records(rows):
    pairs, by_id = defaultdict(dict), {}
    for row in rows:
        group, scene = row["group"], row["scene"]
        if group not in GROUPS or scene not in SCENES or not row["pair_id"].strip():
            raise ValueError("invalid group, scene, or pair_id")
        if any(row[key] != value for key, value in FIXED.items()):
            raise ValueError("capture settings differ from the fixed matrix")
        exposure = float(row["exposure_s"])
        temperature = float(row["temperature_c"])
        if not math.isfinite(exposure) or exposure <= 0 or not math.isfinite(temperature):
            raise ValueError("invalid exposure or temperature")
        if any(not row[key].strip() for key in
               ("path", "slot", "volume_generation", "readout", "optics")):
            raise ValueError("missing capture path, slot, volume, readout, or optics")
        if row["decision"] not in ("", "unconfirmed", "pass", "fail"):
            raise ValueError("invalid capture decision")
        if row["sample_id"]:
            if row["sample_id"] in by_id:
                raise ValueError("repeated capture ID")
            by_id[row["sample_id"]] = row
        key = (exposure, scene, row["pair_id"])
        if group in pairs[key]:
            raise ValueError("repeated group within a pair")
        pairs[key][group] = row
    return pairs, by_id


def measure(capture, seed_path, metrics_path, mapping_path, roi, green_dn, hot_dn, fft_size):
    rows = csv_rows(capture)
    prepared_records(rows)
    seed = seed_path.read_text(encoding="utf-8").strip()
    if not seed:
        raise ValueError("blind seed is empty")
    if (metrics_path.resolve() == mapping_path.resolve()
            or metrics_path.exists() or mapping_path.exists()):
        raise ValueError("choose distinct new output paths")
    if roi and (roi < 12 or roi % 2):
        raise ValueError("ROI must be even and >=12, or 0 for full mosaic")
    if min(green_dn, hot_dn) < 0 or fft_size < 6:
        raise ValueError("invalid threshold or FFT size")
    base = capture.parent
    result, private, by_capture_id, seen = {}, {}, {}, set()
    for row in rows:
        path = path_for(base, row)
        digest = file_hash(path)
        if row["sha256"] and row["sha256"].lower() != digest:
            raise ValueError("capture hash mismatch")
        key = blind_id(seed, digest)
        if key in seen:
            raise ValueError("duplicate RAW content in capture records")
        seen.add(key)
        private[key] = dict(row, sha256=digest, path=str(path))
        if row["sample_id"]:
            by_capture_id[row["sample_id"]] = key
    for key, row in sorted(private.items()):
        try:
            image, meta = load_raw(Path(row["path"]))
            view = image
            origin = (0, 0)
            if roi:
                h, w = image.shape
                n = min(roi, h//2*2, w//2*2)
                y, x = (h-n)//4*2, (w-n)//4*2
                origin = (y, x)
                view = image[y:y+n, x:x+n]
            item = dict(meta=meta, origin=origin, roi_shape=view.shape,
                        phases=mosaic_metrics(view, meta["cfa"], meta["black"],
                                              green_dn, fft_size))
            if row["scene"] == "star":
                dark_key = by_capture_id.get(row["dark_id"])
                if not dark_key:
                    raise ValueError("star capture needs a recorded matched dark_id")
                dark_record = private[dark_key]
                if (dark_record["scene"] != "dark" or any(
                        dark_record[field] != row[field] for field in ("group", "readout")
                ) or float(dark_record["exposure_s"]) != float(row["exposure_s"])):
                    raise ValueError("star/dark exposure, group or readout mismatch")
                dark, dark_meta = load_raw(Path(dark_record["path"]))
                if any(dark_meta[field] != meta[field] for field in
                       ("shape", "black", "white", "cfa", "source")):
                    raise ValueError("star/dark mosaic mismatch")
                if not row["stars"]:
                    raise ValueError("missing star coordinate list")
                stars = json.loads(row["stars"])
                if not isinstance(stars, dict) or not stars:
                    raise ValueError("stars must map registered IDs to [x,y]")
                measured = {}
                for name, (x, y) in stars.items():
                    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
                        raise ValueError("invalid registered star ID")
                    measured[name] = photometry(image, dark, meta["cfa"], meta["black"],
                                                meta["white"], float(x), float(y), hot_dn)
                item["stars"] = measured
            result[key] = item
        except Exception as error:
            raise ValueError(f"sample {key}: {type(error).__name__}: {error}") from error
    dump(mapping_path, dict(schema=1, samples=private))
    dump(metrics_path, dict(schema=1, settings=dict(roi=roi, green_dn=green_dn,
                                                    hot_dn=hot_dn, fft_size=fft_size),
                            samples=result))


def matched_meta(items):
    first = items[0]["meta"]
    return all(all(item["meta"][field] == first[field] for field in
                   ("shape", "cfa", "black", "white", "bit_tag", "container_dtype", "source"))
               and item["origin"] == items[0]["origin"]
               and item["roi_shape"] == items[0]["roi_shape"] for item in items[1:])


def review_settings(review):
    limits = ("min_centers", "min_stock_equal", "min_b_change",
              "max_restore_difference", "max_temperature_difference")
    for key in limits:
        value = review[key]
        if value is None:
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"invalid {key}")
        if key == "min_centers" and (type(value) is not int or value < 1):
            raise ValueError("min_centers must be a positive integer")
        if key in limits[1:4] and (value > 1 or (key == "min_b_change" and value == 0)):
            raise ValueError(f"invalid rate for {key}")
    if type(review["min_pairs"]) is not int or review["min_pairs"] < 1:
        raise ValueError("min_pairs must be a positive integer")


def dark_checks(exposure, items, review):
    checks = []
    for phase, row in items[0]["phases"].items():
        topology = "cross8" if row["color"] == "G" else "same8"
        a, b, restored = [item["phases"][phase][topology] for item in items]
        checks.append(dict(phase=phase, topology=topology, A=a, B=b, A_restore=restored))
        names = ("min_centers", "min_stock_equal", "min_b_change", "max_restore_difference")
        if any(review[name] is None for name in names):
            return "unconfirmed", "thresholds missing", checks
    issues, unknown = [], []
    for check in checks:
        phase = check["phase"]
        a, b, restored = [check[group] for group in GROUPS]
        if min(a["n"], b["n"], restored["n"]) < review["min_centers"]:
            unknown.append(f"{phase} has too few eligible centers")
            continue
        tolerance = review["max_restore_difference"]
        for metric in ("equal_rate", "above_rate"):
            if abs(a[metric]-restored[metric]) > tolerance:
                issues.append(f"{phase} A recovery exceeds tolerance for {metric}")
        if exposure == 3.2:
            for metric in ("equal_rate", "above_rate"):
                if abs(a[metric]-b[metric]) > tolerance:
                    issues.append(f"{phase} short reference shifts for {metric}")
            continue
        if min(a["equal_rate"], restored["equal_rate"]) < review["min_stock_equal"]:
            unknown.append(f"{phase} stock fingerprint below threshold")
        elif (min(a["equal_rate"], restored["equal_rate"])-b["equal_rate"]
              < review["min_b_change"] or
              b["above_rate"]-max(a["above_rate"], restored["above_rate"])
              < review["min_b_change"]):
            issues.append(f"{phase} B effect below threshold")
    if issues:
        return "fail", "; ".join(issues), checks
    if unknown:
        return "unconfirmed", "; ".join(unknown), checks
    return "pass", "dark rate criteria met", checks


def star_checks(items):
    stars = [item.get("stars", {}) for item in items]
    common = set(stars[0]).intersection(*stars[1:])
    rows = []
    for name in sorted(common):
        observations = [group[name] for group in stars]
        rows.append(dict(star_id=name, **dict(zip(GROUPS, observations))))
    if any(set(group) != common for group in stars):
        return "unconfirmed", "registered star IDs differ across captures", rows
    if not any(all(row[group]["status"] == "ok" for group in GROUPS) for row in rows):
        return "unconfirmed", "no usable registered star triplet", rows
    return "pass", "registered star measurements available for review", rows


def assess(metrics_path, mapping_path, seed_path, review_path, output):
    metrics = read_json(metrics_path)["samples"]
    mapping = read_json(mapping_path)["samples"]
    review = read_json(review_path)
    review_settings(review)
    seed = seed_path.read_text(encoding="utf-8").strip()
    if (not seed or metrics.keys() != mapping.keys()
            or any(not re.fullmatch(r"[0-9a-f]{64}", row["sha256"])
                   or blind_id(seed, row["sha256"]) != key for key, row in mapping.items())):
        raise ValueError("metrics/mapping IDs or seed do not agree")
    pairs, _ = prepared_records([dict(row, blind=key) for key, row in mapping.items()])
    summaries, details = [], []
    for (exposure, scene, pair), groups in sorted(pairs.items()):
        row = dict(exposure_s=exposure, scene=scene, pair_id=pair,
                   status="unconfirmed", reason="incomplete A/B/A triplet",
                   ids={group: record["blind"] for group, record in groups.items()})
        details.append(row)
        if any(record["decision"] == "fail" for record in groups.values()):
            row.update(status="fail", reason="capture marked failed")
            continue
        if groups.keys() != set(GROUPS):
            continue
        records = [groups[group] for group in GROUPS]
        items = [metrics[record["blind"]] for record in records]
        temperatures = [float(record["temperature_c"]) for record in records]
        limit = review["max_temperature_difference"]
        if not matched_meta(items):
            row.update(status="fail", reason="geometry, CFA, levels, or decoder mismatch")
        elif any(len({record[field] for record in records}) != 1 for field in ("readout", "optics")):
            row.update(status="fail", reason="readout or optics mismatch")
        elif limit is None:
            row.update(reason="temperature tolerance missing")
        elif max(temperatures)-min(temperatures) > limit:
            row.update(status="fail", reason="temperature spread exceeds tolerance")
        elif any(item["meta"]["source"] == "synthetic" for item in items):
            row.update(reason="synthetic data validates metrics only")
            row["measurements"] = (dark_checks(exposure, items, review)[2] if scene == "dark"
                                   else star_checks(items)[2])
        elif not all(record["probe_ref"].strip() for record in records):
            row.update(reason="missing probe references")
        else:
            status, reason, measurements = (dark_checks(exposure, items, review)
                                            if scene == "dark" else star_checks(items))
            if status == "fail":
                gates = review.get("exposures", {}).get(f"{exposure:g}", {})
                prerequisites = ("same_frame_probe", "raw_precision", "capture_controls")
                if any(gates.get(gate, {}).get("status") != "pass"
                       or not gates[gate].get("ref", "").strip() for gate in prerequisites):
                    status = "unconfirmed"
                    reason = f"capture/consumption evidence pending; {reason}"
            row.update(status=status, reason=reason, measurements=measurements)
    exposures = list(EXPOSURES) + sorted({e for e, _, _ in pairs} - set(EXPOSURES))
    for exposure in exposures:
        gate_values = review.get("exposures", {}).get(f"{exposure:g}", {})
        pending, failed = [], []
        for gate in GATES:
            entry = gate_values.get(gate, {})
            status = entry.get("status", "unconfirmed")
            if status not in ("pass", "fail", "unconfirmed"):
                raise ValueError(f"invalid review status for {gate}")
            if status == "unconfirmed" or not entry.get("ref", "").strip():
                pending.append(gate)
            elif status == "fail":
                failed.append(gate)
        reasons = [f"failed review: {gate}" for gate in failed]
        reasons.extend(f"pending review: {gate}" for gate in pending)
        failed_pairs = False
        insufficient = False
        for scene in SCENES:
            relevant = [row for row in details
                        if row["exposure_s"] == exposure and row["scene"] == scene]
            failed_pairs |= any(row["status"] == "fail" for row in relevant)
            passed = sum(row["status"] == "pass" for row in relevant)
            insufficient |= passed < review["min_pairs"] or any(
                row["status"] == "unconfirmed" for row in relevant)
            reasons.append(f"{scene}: {passed}/{len(relevant)} pair checks passed")
        if failed or failed_pairs:
            status = "fail"
        elif pending or insufficient:
            status = "unconfirmed"
        else:
            status = "pass"
        summaries.append(dict(exposure_s=exposure, status=status, reasons=reasons))
    core = [row["status"] for row in summaries if row["exposure_s"] in EXPOSURES]
    overall = "fail" if "fail" in core else "pass" if set(core) == {"pass"} else "unconfirmed"
    output.mkdir()
    dump(output / "decision.json", dict(status=overall, exposures=summaries, pairs=details))
    with (output / "decision.csv").open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, ("exposure_s", "status", "reasons"))
        writer.writeheader()
        for row in summaries:
            writer.writerow(dict(row, reasons="; ".join(row["reasons"])))
    lines = ["# Lim28 A/B/A", "", f"Overall: **{overall}**", "",
             "| Exposure (s) | Status | Evidence summary |", "|---|---|---|"]
    lines += [f"| {row['exposure_s']:g} | {row['status']} | "
              + "; ".join(row["reasons"]) + " |" for row in summaries]
    (output / "decision.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    template = commands.add_parser("templates")
    template.add_argument("output", type=Path)
    template.add_argument("--repeats", type=int, default=8)
    metric = commands.add_parser("measure")
    for arg in ("capture", "seed_file", "metrics", "private_mapping"):
        metric.add_argument(arg, type=Path)
    metric.add_argument("--roi", type=int, default=1024)
    metric.add_argument("--green-dn", type=int, default=520)
    metric.add_argument("--hot-dn", type=int, default=32)
    metric.add_argument("--fft-size", type=int, default=512)
    decision = commands.add_parser("assess")
    for arg in ("metrics", "private_mapping", "seed_file", "review", "output"):
        decision.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "templates":
            if args.repeats < 1:
                raise ValueError("repeats must be positive")
            templates(args.output, args.repeats)
        elif args.command == "measure":
            measure(args.capture, args.seed_file, args.metrics, args.private_mapping,
                    args.roi, args.green_dn, args.hot_dn, args.fft_size)
        else:
            assess(args.metrics, args.private_mapping, args.seed_file, args.review, args.output)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        print(f"lim28: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
