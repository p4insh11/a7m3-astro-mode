#!/usr/bin/env python3
"""Analyze one offline Sony interval-capture round using the Python standard library."""

import argparse
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import struct
import subprocess
import tempfile


METERING = {0: "unknown", 1: "average", 2: "center", 3: "spot", 4: "multi-spot",
            5: "multi", 6: "partial", 255: "other"}
PROGRAM = {0: "undefined", 1: "M", 2: "P", 3: "A", 4: "S"}
FRAME_FIELDS = (
    "filename", "paired_jpeg", "sequence", "file_counter", "camera_clock",
    "monotonic_s", "alignment_source", "time_uncertainty_s", "tv_s", "av_f", "iso",
    "comp_ev", "metering", "exposure_program", "ev", "interval_s",
    "interval_uncertainty_s", "light_ev", "iso_step_ev", "iso_flags", "roi_median", "roi_source", "flags", "diagnostics",
)


def jpeg_exif(stream):
    """Return the APP1 TIFF segment, stopping before JPEG scan data."""
    while stream.read(1) == b"\xff":
        marker = stream.read(1)
        while marker == b"\xff":
            marker = stream.read(1)
        if not marker or marker in (b"\xda", b"\xd9"):
            break
        if marker == b"\x01" or 0xD0 <= marker[0] <= 0xD7:
            continue
        size = struct.unpack(">H", stream.read(2))[0]
        if size < 2:
            raise ValueError("invalid JPEG segment length")
        payload = stream.read(size - 2)
        if len(payload) != size - 2:
            raise ValueError("truncated JPEG segment")
        if marker == b"\xe1" and payload.startswith(b"Exif\0\0"):
            return payload[6:]
    raise ValueError("JPEG has no EXIF APP1")


def exif_tags(stream):
    """Read only IFD0 and ExifIFD metadata; Sony MakerNote is intentionally opaque."""
    header = stream.read(8)
    endian = {b"II": "<", b"MM": ">"}.get(header[:2])
    if endian is None or len(header) != 8:
        raise ValueError("missing TIFF header")
    magic, root = struct.unpack(endian + "HI", header[2:])
    if magic != 42:
        raise ValueError("unsupported TIFF format")

    def read_ifd(offset, wanted):
        if offset < 8:
            raise ValueError("invalid IFD offset")
        stream.seek(offset)
        count = struct.unpack(endian + "H", stream.read(2))[0]
        tags = {}
        for _ in range(count):
            entry = stream.read(12)
            tag, kind, length = struct.unpack(endian + "HHI", entry[:8])
            sizes = {2: 1, 3: 2, 4: 4, 5: 8, 9: 4, 10: 8}
            if tag not in wanted or kind not in sizes or not 0 < length <= 128:
                continue
            size = length * sizes[kind]
            data = entry[8:8 + size]
            if size > 4:
                resume = stream.tell()
                stream.seek(struct.unpack(endian + "I", entry[8:])[0])
                data = stream.read(size)
                stream.seek(resume)
            if len(data) != size:
                raise ValueError("truncated TIFF metadata")
            if kind == 2:
                tags[tag] = data.split(b"\0", 1)[0].decode("ascii", "replace").strip()
            elif kind in (5, 10):
                numerator, denominator = struct.unpack_from(endian + ("II" if kind == 5 else "ii"), data)
                if denominator:
                    tags[tag] = numerator / denominator
            else:
                tags[tag] = struct.unpack_from(endian + {3: "H", 4: "I", 9: "i"}[kind], data)[0]
        return tags

    exposure = {0x829A, 0x829D, 0x8822, 0x8827, 0x8832, 0x9003, 0x9004,
                0x9201, 0x9202, 0x9204, 0x9207, 0x9290, 0x9291, 0x9292}
    tags = read_ifd(root, exposure | {0x0132, 0x8769})
    pointer = tags.get(0x8769)
    if isinstance(pointer, int):
        tags.update(read_ifd(pointer, exposure))
    return tags


def camera_time(value):
    if not isinstance(value, str):
        raise ValueError("camera time must be text")
    return datetime.strptime(value, "%Y:%m:%d %H:%M:%S.%f" if "." in value
                             else "%Y:%m:%d %H:%M:%S")


def metadata(path):
    from io import BytesIO

    with path.open("rb") as stream:
        if stream.read(2) == b"\xff\xd8":
            tags = exif_tags(BytesIO(jpeg_exif(stream)))
        else:
            stream.seek(0)
            tags = exif_tags(stream)
    fields = {}
    for name, tag in (("tv_s", 0x829A), ("av_f", 0x829D), ("iso", 0x8827), ("comp_ev", 0x9204)):
        fields[name] = tags.get(tag)
    if fields["iso"] in (None, 65535):
        fields["iso"] = tags.get(0x8832)
    for name, tag, scale in (("tv_s", 0x9201, -1), ("av_f", 0x9202, 0.5)):
        apex = tags.get(tag)
        if fields[name] is None and isinstance(apex, (int, float)) and abs(apex) <= 64:
            fields[name] = 2 ** (scale * apex)
    for name in ("tv_s", "av_f", "iso", "comp_ev"):
        value = fields[name]
        if not isinstance(value, (float, int)) or (name != "comp_ev" and value <= 0):
            fields[name] = None
    for name, tag, lookup in (("metering", 0x9207, METERING), ("exposure_program", 0x8822, PROGRAM)):
        value = tags.get(tag)
        fields[name] = lookup.get(value, str(value)) if value is not None else None

    fields["camera_clock"] = None
    for tag, subtag in ((0x9003, 0x9291), (0x9004, 0x9292), (0x0132, 0x9290)):
        value, subsec = tags.get(tag), tags.get(subtag)
        if not isinstance(value, str):
            continue
        if isinstance(subsec, str) and re.fullmatch(r"[0-9]{1,6}", subsec):
            value += "." + subsec
        try:
            camera_time(value)
        except ValueError:
            continue
        fields["camera_clock"] = value
        fields["clock_quantum"] = 10 ** -len(subsec) if "." in value else 1
        if tag != 0x9003:
            fields["diagnostics"] = "fallback camera timestamp"
        break
    return fields


def roi_bounds(roi, width, height):
    left, top, right, bottom = roi
    return int(left * width), int(top * height), math.ceil(right * width), math.ceil(bottom * height)


def bmp_median(data, roi):
    """Decode an uncompressed 24/32-bit sips BMP; report weighted display-code luma."""
    if data[:2] != b"BM" or len(data) < 54:
        raise ValueError("invalid BMP")
    offset, header, width, height, planes, bits, compression = struct.unpack_from("<IIiiHHI", data, 10)
    if header < 40 or offset < 14 + header or width <= 0 or height == 0 or planes != 1:
        raise ValueError("unsupported BMP header")
    if bits not in (24, 32) or compression:
        raise ValueError("unsupported BMP encoding")
    stride = ((width * bits + 31) // 32) * 4
    if offset + stride * abs(height) > len(data):
        raise ValueError("truncated BMP pixels")
    left, top, right, bottom = roi_bounds(roi, width, abs(height))
    histogram = [0] * 256
    for y in range(top, bottom):
        start = offset + stride * (abs(height) - 1 - y if height > 0 else y)
        for x in range(left, right):
            pixel = start + x * (bits // 8)
            blue, green, red = data[pixel:pixel + 3]
            histogram[(54 * red + 183 * green + 19 * blue + 128) // 256] += 1
    total = (right - left) * (bottom - top)
    ranks = [(total - 1) // 2, total // 2]
    count = 0
    middle = []
    for value, frequency in enumerate(histogram):
        count += frequency
        while ranks and count > ranks[0]:
            middle.append(value)
            ranks.pop(0)
    return statistics.mean(middle)


def roi_brightness(path, jpeg, args, settings, sips):
    errors = []
    if args.rawpy_module is not None and path.suffix.lower() == ".arw":
        try:
            with args.rawpy_module.imread(str(path)) as raw:
                pixels = raw.raw_image_visible
                left, top, right, bottom = roi_bounds(settings["roi"], pixels.shape[1], pixels.shape[0])
                color_ids = raw.raw_colors_visible[top:bottom, left:right]
                patch = pixels[top:bottom, left:right]
                green_values = []
                for index, channel in enumerate(raw.color_desc):
                    if channel == ord("G"):
                        values = patch[color_ids == index].astype(float)
                        green_values.extend(values - raw.black_level_per_channel[index])
                if not green_values:
                    raise ValueError("no green photosites in ROI")
                return statistics.median(green_values), "raw_green_dn", ""
        except (args.rawpy_module.LibRawError, OSError, ValueError) as error:
            errors.append(f"rawpy: {error}")

    if sips:
        preview = jpeg or path
        try:
            with tempfile.TemporaryDirectory(prefix="interval-roi-") as directory:
                bmp = Path(directory) / "preview.bmp"
                result = subprocess.run([sips, "-Z", "640", "-s", "format", "bmp", str(preview),
                                         "--out", str(bmp)], capture_output=True, timeout=30)
                if result.returncode or not bmp.is_file():
                    raise ValueError("sips could not render image")
                value = bmp_median(bmp.read_bytes(), settings["roi"])
            source = "jpeg_display_luma" if preview.suffix.lower() in (".jpg", ".jpeg") else "arw_render_luma"
            return value, source, "; ".join(errors)
        except (OSError, ValueError, subprocess.TimeoutExpired, struct.error) as error:
            errors.append(f"preview: {error}")
    return None, "exif_only", "; ".join(errors)


def number(value, label):
    try:
        result = float(value)
        if isinstance(value, bool) or not math.isfinite(result):
            raise ValueError
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f"{label}: expected a finite number") from None
    return result


def load_settings(path):
    settings = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(settings, dict):
        raise ValueError("settings must be a JSON object")
    if settings.get("capture_path") not in ("internal", "external"):
        raise ValueError("capture_path must be internal or external")
    if settings.get("lighting") not in ("constant", "step", "ramp"):
        raise ValueError("lighting must be constant, step or ramp")
    for key, default in (("requested_interval_s", None), ("ev_threshold", 0.5),
                         ("timing_tolerance_s", 0.35), ("clock_uncertainty_s", 0.0)):
        settings[key] = number(settings.get(key, default), key)
        if settings[key] < 0 or (key in ("requested_interval_s", "ev_threshold") and not settings[key]):
            raise ValueError(f"{key}: out of range")
    roi = settings.get("roi", [0.4, 0.4, 0.6, 0.6])
    if not isinstance(roi, list) or len(roi) != 4:
        raise ValueError("roi must be [left, top, right, bottom]")
    x0, y0, x1, y1 = [number(value, "roi") for value in roi]
    if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        raise ValueError("roi must be normalized and nonempty")
    settings["roi"] = [x0, y0, x1, y1]
    anchor = settings.get("clock_anchor")
    if anchor is not None:
        if not isinstance(anchor, dict):
            raise ValueError("clock_anchor must be null or an object")
        camera_time(anchor.get("camera_clock"))
        anchor["monotonic_s"] = number(anchor.get("monotonic_s"), "clock_anchor.monotonic_s")
    config = settings.get("iso_auto")
    if config is not None:
        if not isinstance(config, dict) or settings["lighting"] != "ramp" or settings.get("exposure_mode") != "A":
            raise ValueError("iso_auto requires an object, ramp lighting and A exposure_mode")
        for key in ("min", "max", "tv_limit_s"):
            config[key] = number(config.get(key, 30 if key == "tv_limit_s" else None), f"iso_auto.{key}")
            if config[key] <= 0:
                raise ValueError(f"iso_auto.{key} must be positive")
        if config["min"] >= config["max"]:
            raise ValueError("iso_auto.min must be below max")
    return settings


def load_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f"{path.name}: expected columns {', '.join(required)}")
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path.name}:{line}: malformed row")
            yield {name: value.strip() for name, value in row.items()}


def load_events(path, settings):
    events = []
    markers = {}
    for row in load_csv(path, ("monotonic_s", "event", "amplitude_ev")):
        when = number(row["monotonic_s"], "events.monotonic_s")
        kind = row["event"]
        if not kind:
            raise ValueError("events.event must be nonempty")
        uncertainty = number(row.get("uncertainty_s") or settings["clock_uncertainty_s"],
                             "event uncertainty_s")
        if uncertainty < 0:
            raise ValueError("event uncertainty_s must be nonnegative")
        row.update(monotonic_s=when, amplitude_ev=number(row["amplitude_ev"], "amplitude_ev")
                   if row["amplitude_ev"] else None, uncertainty_s=uncertainty)
        if kind == "step" and not row["amplitude_ev"]:
            raise ValueError("step requires a nonzero signed amplitude_ev")
        if kind == "dim" and (row["amplitude_ev"] is None or row["amplitude_ev"] >= 0):
            raise ValueError("dim requires a negative relative amplitude_ev")
        if kind == "frame":
            name = row.get("filename")
            if not name or name.casefold() in markers:
                raise ValueError("frame events require a unique filename")
            markers[name.casefold()] = (when, uncertainty)
        events.append(row)
    steps = [event for event in events if event["event"] == "step"]
    if bool(steps) != (settings["lighting"] == "step"):
        raise ValueError("lighting setting and step events disagree")
    if len({step["monotonic_s"] for step in steps}) != len(steps):
        raise ValueError("step timestamps must be distinct")
    return sorted(events, key=lambda event: event["monotonic_s"]), markers


def file_key(path):
    return tuple(int(part) if part.isascii() and part.isdigit() else part.casefold()
                 for part in re.split(r"([0-9]+)", path.name))


def collect(args, settings, markers):
    groups = {}
    for path in sorted(args.frames.iterdir(), key=file_key):
        if path.is_file() and path.suffix.lower() in (".arw", ".jpg", ".jpeg"):
            groups.setdefault(path.stem.casefold(), []).append(path)
    if not groups:
        raise ValueError("no ARW/JPG frames found")
    sips = shutil.which("sips") if not args.no_preview else None
    anchor = settings["clock_anchor"] if "clock_anchor" in settings else None
    rows = []
    used_markers = set()
    previous = None
    for seq, files in enumerate(groups.values(), 1):
        raw = [item for item in files if item.suffix.lower() == ".arw"]
        jpg = [item for item in files if item.suffix.lower() != ".arw"]
        if len(raw) > 1 or len(jpg) > 1:
            raise ValueError(f"ambiguous matching filenames: {files[0].stem}")
        path = (raw or jpg)[0]
        paired = jpg[0] if raw and jpg else None
        flags, diagnostics = [], []
        row = dict.fromkeys(FRAME_FIELDS)
        row.update(filename=path.name, paired_jpeg=paired.name if paired else None,
                   sequence=seq, flags=flags, diagnostics=diagnostics)
        try:
            info = metadata(path)
        except (ValueError, OSError, struct.error) as error:
            info = {}
            diagnostics.append(f"EXIF: {error}")
        diagnostics_text = info.pop("diagnostics", None)
        if diagnostics_text:
            diagnostics.append(diagnostics_text)
        row.update(info)
        t, aperture, iso = row["tv_s"], row["av_f"], row["iso"]
        if t and aperture and iso:
            row["ev"] = 2 * math.log2(aperture) - math.log2(t) - math.log2(iso / 100)
        else:
            flags.append("missing_ev")

        count = re.search(r"([0-9]+)$", path.stem)
        prefix = path.stem[:count.start()].casefold() if count else None
        row["file_counter"] = int(count[1]) if count else None
        keys = [item.name.casefold() for item in files if item.name.casefold() in markers]
        if len(keys) > 1:
            raise ValueError(f"multiple frame markers for {path.name}")
        if keys:
            used_markers.update(keys)
            row["monotonic_s"], row["time_uncertainty_s"] = markers[keys[0]]
            row["alignment_source"] = "frame_event"
        elif anchor and row["camera_clock"]:
            delta = camera_time(row["camera_clock"]) - camera_time(anchor["camera_clock"])
            row["monotonic_s"] = anchor["monotonic_s"] + delta.total_seconds()
            row["time_uncertainty_s"] = settings["clock_uncertainty_s"] + row["clock_quantum"]
            row["alignment_source"] = "clock_anchor"

        if previous is not None:
            if prefix is not None and prefix == previous_prefix and previous["file_counter"] is not None:
                gap = row["file_counter"] - previous["file_counter"]
                if gap != 1:
                    flags.append("file_counter_discontinuity")
            if row["alignment_source"] == previous["alignment_source"] == "frame_event":
                row["interval_s"] = row["monotonic_s"] - previous["monotonic_s"]
                row["interval_uncertainty_s"] = row["time_uncertainty_s"] + previous["time_uncertainty_s"]
            elif row["camera_clock"] and previous["camera_clock"]:
                delta = camera_time(row["camera_clock"]) - camera_time(previous["camera_clock"])
                row["interval_s"] = delta.total_seconds()
                row["interval_uncertainty_s"] = max(row["clock_quantum"], previous["clock_quantum"])
            if row["interval_s"] is not None:
                if row["interval_s"] < 0:
                    flags.append("clock_or_frame_order_reversal")
                elif (abs(row["interval_s"] - settings["requested_interval_s"])
                      > settings["timing_tolerance_s"] + row["interval_uncertainty_s"]):
                    flags.append("cadence_deviation")
            else:
                flags.append("unknown_interval")
        else:
            flags.append("first_frame")
        value, source, warning = roi_brightness(path, paired, args, settings, sips)
        row.update(roi_median=value, roi_source=source)
        if warning:
            diagnostics.append(warning)
        rows.append(row)
        previous, previous_prefix = row, prefix
    if used_markers != markers.keys():
        raise ValueError(f"unmatched frame events: {', '.join(sorted(markers.keys() - used_markers))}")
    return rows


def midpoint(values):
    return statistics.median(values) if values else None


def step_window(rows, event, start, stop, threshold, light):
    when = event["monotonic_s"]
    before_step = when - event["uncertainty_s"]
    after_step = when + event["uncertainty_s"]
    pre, post = [], []
    ambiguous = []
    contiguous = True
    for row in rows:
        time = row["monotonic_s"]
        if time is None:
            contiguous = False
            continue
        uncertainty = row["time_uncertainty_s"]
        lower, upper = time - uncertainty, time + uncertainty
        if upper <= start or lower >= stop:
            continue
        if start < lower and row["tv_s"] and upper + row["tv_s"] < before_step:
            if row["ev"] is not None and row["sequence"] > 1:
                pre.append(row)
        elif after_step < lower and upper < stop:
            post.append(row)
        else:
            ambiguous.append(row["sequence"])
            row["flags"].append("step_alignment_ambiguous")

    measured_before = midpoint([ev for time, ev in light if start < time < before_step])
    measured_after = midpoint([ev for time, ev in light if after_step < time < stop])
    measured_step = (measured_after - measured_before
                     if measured_before is not None and measured_after is not None else None)
    amplitude = measured_step if measured_step is not None else event["amplitude_ev"]
    baseline = midpoint([row["ev"] for row in pre[-3:]])
    tail = midpoint([row["ev"] for row in post[-3:] if row["ev"] is not None])
    result = dict(monotonic_s=when, nominal_step_ev=event["amplitude_ev"], measured_step_ev=measured_step,
                  baseline_ev=baseline, tail_ev=tail, observed_change_ev=None, post_frames=len(post),
                  ambiguous_frames=ambiguous, first_response_frame=None, frames_before_response=None,
                  first_settled_frame=None, frames_before_settling=None, complete_post=False,
                  status="insufficient_evidence")
    if baseline is None or len(pre) < 2 or not post:
        return result
    result["observed_change_ev"] = tail - baseline if tail is not None else None
    direction = 1 if amplitude > 0 else -1
    target = baseline + amplitude
    complete_post = contiguous and not ambiguous
    continuity_flags = {"file_counter_discontinuity", "clock_or_frame_order_reversal",
                        "cadence_deviation", "unknown_interval"}
    result["complete_post"] = complete_post and all(
        row["ev"] is not None and not continuity_flags.intersection(row["flags"]) for row in post)
    for offset, row in enumerate(post):
        if row["ev"] is None or continuity_flags.intersection(row["flags"]):
            complete_post = False
        if (row["ev"] is not None and direction * (row["ev"] - baseline) >= threshold
                and result["first_response_frame"] is None):
            result["first_response_frame"] = row["sequence"]
            if complete_post:
                result["frames_before_response"] = offset
        following = post[offset:]
        if (len(following) >= 2 and all(item["ev"] is not None and abs(item["ev"] - target) <= threshold
                                       for item in following)):
            result["first_settled_frame"] = row["sequence"]
            if complete_post:
                result["frames_before_settling"] = offset
            break

    if abs(amplitude) < 2 * threshold:
        result["status"] = "step_too_small"
    elif result["first_settled_frame"] is None:
        result["status"] = "no_observed_response" if result["first_response_frame"] is None else "not_settled"
    elif result["frames_before_settling"] is None or result["frames_before_response"] is None:
        result["status"] = "response_timing_uncertain"
    else:
        result["status"] = "settled"
    lag = result["frames_before_response"]
    if result["status"] != "step_too_small" and lag is not None and lag > 0:
        for row in post[:lag]:
            row["flags"].append("step_response_delay_candidate")
    if (result["status"] == "no_observed_response" and result["complete_post"]
            and len(post) >= 3 and post[0]["exposure_program"] == "A"):
        for row in post:
            row["flags"].append("step_no_response_candidate")
    return result


def summarize(rows, events, settings, light):
    threshold = settings["ev_threshold"]
    steps = [event for event in events if event["event"] == "step"]
    later = [row for row in rows[1:] if row["ev"] is not None]
    baseline = midpoint([row["ev"] for row in later]) if settings["lighting"] == "constant" and len(later) >= 5 else None
    if baseline is not None:
        for row in rows:
            if row["ev"] is not None and abs(row["ev"] - baseline) >= threshold:
                direction = "darker_setting" if row["ev"] > baseline else "brighter_setting"
                prefix = "first_frame_ev" if row["sequence"] == 1 else "constant_ev_outlier"
                row["flags"].append(f"{prefix}:{direction}")
    windows = [step_window(rows, step, steps[i - 1]["monotonic_s"] if i else -math.inf,
                           steps[i + 1]["monotonic_s"] if i + 1 < len(steps) else math.inf,
                           threshold, light) for i, step in enumerate(steps)]
    cadence = [row["interval_s"] for row in rows if row["interval_s"] is not None and row["interval_s"] >= 0]
    anomalies = [row["sequence"] for row in rows if any(
        flag.startswith(("constant_ev_outlier:", "step_response_delay_candidate",
                         "step_no_response_candidate")) for flag in row["flags"])]
    indexed = {row["sequence"]: row for row in rows}
    coincident = [seq for seq in anomalies if {"cadence_deviation", "file_counter_discontinuity"}
                  .intersection(indexed[seq]["flags"])]
    persistent_steps = [window for window in windows if window["status"] == "no_observed_response"
                        and window["post_frames"] >= 3 and window["complete_post"]
                        and settings.get("exposure_mode") == "A"]
    readings = [ev for _, ev in light]
    hints = []
    if coincident:
        hints.append("曝光候选和节奏/编号异常同帧，值得复核定时交错或写卡背压。")
    if persistent_steps:
        hints.append("阶跃后未观察到预期方向响应，复核锁保持、A 档曝光范围及实际照明。")
    if any(window["frames_before_response"] and window["status"] != "step_too_small" for window in windows):
        hints.append("观测到曝光响应滞后，比较同光变下的 HIGH/LOW 与普通单张。")
    if not hints:
        hints.append("本轮没有足够的同帧证据指向定时或写卡耦合。")
    summary = dict(condition=settings.get("condition"), capture_path=settings["capture_path"],
                settings=settings, frame_count=len(rows), ev_frames=sum(row["ev"] is not None for row in rows),
                requested_interval_s=settings["requested_interval_s"], median_actual_interval_s=midpoint(cadence),
                constant_baseline_ev=baseline, ev_threshold=threshold, lighting=settings["lighting"],
                roi_sources=sorted({row["roi_source"] for row in rows}), anomaly_frames=anomalies,
                cadence_coincident_frames=coincident, step_responses=windows, hints=hints,
                light_sample_count=len(readings), light_range_ev=max(readings) - min(readings) if readings else None,
                flagged_frames={str(row["sequence"]): row["flags"] for row in rows if row["flags"]},
                event_log=events)


    if settings.get("iso_auto"):
        summary["iso_analysis"] = analyze_iso(rows, events, settings["iso_auto"], light)
    return summary


def analyze_iso(rows, events, config, light):
    """Screen observed plateaus; require aligned dimming and exposure headroom for a candidate."""
    dim = [event for event in events if event["event"] == "dim"]
    plateaus, run = [], []
    transitions = []
    previous = None

    def finish_run():
        if len(run) < 3:
            return
        first, last = run[0], run[-1]
        drop = (first["light_ev"] - last["light_ev"]
                if all(row["light_ev"] is not None for row in run) else None)
        at_limit = all("tv_limit" in row["iso_flags"] for row in run)
        stable_exposure = max(row["ev"] for row in run) - min(row["ev"] for row in run) < 0.25
        if "iso_max" in first["iso_flags"]:
            status = "configured_iso_max"
        elif "iso_outside_range" in first["iso_flags"]:
            status = "check_iso_settings"
        elif drop is None or drop < 1:
            status = "plateau_light_unconfirmed"
        elif at_limit and stable_exposure:
            status = "iso_stall_candidate"
        else:
            status = "iso_plateau_tv_not_confirmed"
        plateaus.append(dict(first=first["sequence"], last=last["sequence"], iso=first["iso"],
                             light_drop_ev=drop, at_tv_limit=at_limit, status=status))

    for row in rows:
        time, exposure = row["monotonic_s"], row["tv_s"]
        flags = []
        row["iso_flags"] = flags
        if time is not None and exposure:
            low = time - row["time_uncertainty_s"]
            high = time + exposure + row["time_uncertainty_s"]
            if light:
                # Require bracketing samples, so an uncovered exposure is never extrapolated.
                before = [ev for stamp, ev in light if stamp <= low]
                after = [ev for stamp, ev in light if stamp >= high]
                inside = [ev for stamp, ev in light if low < stamp < high]
                if before and after:
                    values = [before[-1], *inside, after[0]]
                    if max(values) - min(values) <= 0.25:
                        row["light_ev"] = midpoint(values)
            elif dim and not any(low <= event["monotonic_s"] + event["uncertainty_s"]
                                 and high >= event["monotonic_s"] - event["uncertainty_s"] for event in dim):
                row["light_ev"] = sum(event["amplitude_ev"] for event in dim
                                      if event["monotonic_s"] < low)
        if exposure and math.isclose(exposure, config["tv_limit_s"], rel_tol=0.02):
            flags.append("tv_limit")
        iso = row["iso"]
        if iso is not None:
            if iso == config["min"]:
                flags.append("iso_min")
            if iso == config["max"]:
                flags.append("iso_max")
            if not config["min"] <= iso <= config["max"]:
                flags.append("iso_outside_range")
        usable = (row["ev"] is not None and row["exposure_program"] in ("A", None))
        interrupted = (previous is not None and ({"file_counter_discontinuity", "clock_or_frame_order_reversal",
                                                 "cadence_deviation", "unknown_interval"} & set(row["flags"])))
        if usable and previous is not None and not interrupted:
            change = math.log2(iso) - math.log2(previous["iso"])
            row["iso_step_ev"] = change
            if change:
                thirds = round(change * 3)
                on_grid = thirds != 0 and abs(change - thirds / 3) <= 0.08
                flags.append("iso_change_near_third_ev_grid" if on_grid else "iso_change_off_third_ev_grid")
                if change > 0 and "tv_limit" in previous["iso_flags"] and "tv_limit" in flags:
                    transitions.append(row["sequence"])
        new_segment = run and (run[-1]["iso"] != iso or
                               ("tv_limit" in run[-1]["iso_flags"]) != ("tv_limit" in flags))
        if not usable or interrupted or new_segment:
            finish_run()
            run.clear()
        if usable:
            run.append(row)
        previous = row if usable else None
    finish_run()
    return dict(usable_frames=sum(row["ev"] is not None and row["exposure_program"] in ("A", None)
                                  for row in rows),
                aligned_light_frames=sum(row["light_ev"] is not None for row in rows),
                light_source="measured" if light else "estimated_dim_events" if dim else "missing",
                first_tv_limit_frame=next((row["sequence"] for row in rows if "tv_limit" in row["iso_flags"]), None),
                first_iso_increase_frame=next((row["sequence"] for row in rows if (row["iso_step_ev"] or 0) > 0), None),
                iso_increases_while_tv_at_limit=transitions, plateaus=plateaus)


def compare(current, other):
    if not isinstance(other, dict):
        raise ValueError("comparison must be an analyzer summary object")
    for key in ("lighting", "requested_interval_s", "ev_threshold"):
        if current[key] != other.get(key):
            raise ValueError(f"comparison differs in {key}")
    if {current["capture_path"], other.get("capture_path")} != {"internal", "external"}:
        raise ValueError("comparison requires internal and external summaries")
    if not isinstance(other.get("anomaly_frames"), list) or not isinstance(other.get("step_responses"), list):
        raise ValueError("comparison lacks analyzer result fields")
    def has_candidate(summary):
        iso = summary.get("iso_analysis")
        if iso is None:
            return bool(summary["anomaly_frames"])
        return any(run["status"] == "iso_stall_candidate" for run in iso["plateaus"])

    current_observed = has_candidate(current)
    other_observed = has_candidate(other)
    internal, external = (current_observed, other_observed) if current["capture_path"] == "internal" else (
        other_observed, current_observed)
    return dict(other_condition=other.get("condition"), internal_candidates=internal, external_candidates=external,
                only_internal_candidates=internal and not external,
                note="仅比较自动标记。需核对两轮数据完整性、实际节奏、曝光模式、阶跃幅度及其余设置。")


def write_outputs(directory, rows, summary):
    directory.mkdir(parents=True, exist_ok=True)
    files = [directory / name for name in ("frames.csv", "summary.json", "report.md")]
    if any(path.exists() or path.is_symlink() for path in files):
        raise ValueError("output files already exist; select a fresh --output directory")
    with files[0].open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, FRAME_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "flags": "; ".join(row["flags"]), "iso_flags": "; ".join(row["iso_flags"] or []), "diagnostics": "; ".join(row["diagnostics"])})
    files[1].write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    report = [
        "# 间隔测光主机分析", "",
        f"路径 `{summary['capture_path']}`，共 {len(rows)} 帧，{summary['ev_frames']} 帧可计算 EV。",
        f"请求间隔 {summary['requested_interval_s']} s，实际间隔中位数 {summary['median_actual_interval_s']} s。",
        f"恒定光基线 EV `{summary['constant_baseline_ev']}`，检测阈值 {summary['ev_threshold']} EV。",
        f"亮度来源 `{', '.join(summary['roi_sources'])}`。exif_only 表示该帧仅保留 EXIF 分析。",
        f"曝光候选帧 `{summary['anomaly_frames']}`，伴随节奏或编号异常的候选 `{summary['cadence_coincident_frames']}`。",
        "",
        " | 帧 | EV | 间隔 (s) | ROI | 标记 |",
        " | --- | ---: | ---: | ---: | --- |",
    ]

    def fmt(value):
        return f"{value:.3f}" if value is not None else "—"

    for row in rows:
        report.append(f"| {row['sequence']} | {fmt(row['ev'])} | {fmt(row['interval_s'])} | "
                      f"{fmt(row['roi_median'])} | {', '.join(row['flags'])} |")
    for index, step in enumerate(summary["step_responses"], 1):
        report.extend(["", f"## 阶跃 {index}", "",
                       f"单调时间 {step['monotonic_s']} s，状态 `{step['status']}`。",
                       f"标称 {step['nominal_step_ev']} EV，外测 {step['measured_step_ev']} EV。"
                       f"曝光设置基线 {fmt(step['baseline_ev'])} EV，末段 {fmt(step['tail_ev'])} EV。",
                       f"首次响应前 {step['frames_before_response']} 帧，"
                       f"持续进入目标范围前 {step['frames_before_settling']} 帧。",
                       f"首个观测响应帧 {step['first_response_frame']}，"
                       f"首个观测稳定帧 {step['first_settled_frame']}，边界不确定帧 {step['ambiguous_frames']}。"])
    report.extend(["", "## 解读", "", *summary["hints"],
                   "正 EV 变化代表更暗的曝光设置。亮度单位依来源而异。",
                   "None 表示缺失或无法确定。编号断点仅提示核对原始文件及实际拍摄计数。"])
    if "iso_analysis" in summary:
        iso = summary["iso_analysis"]
        report.extend(["", "## 自动 ISO", "",
                       f"有效帧 {iso['usable_frames']}，对齐光照帧 {iso['aligned_light_frames']}。",
                       f"首个 Tv 达观察上限帧 {iso['first_tv_limit_frame']}，首次 ISO 增长帧 {iso['first_iso_increase_frame']}。",
                       f"Tv 持续在上限时 ISO 上升的帧 {iso['iso_increases_while_tv_at_limit']}。",
                       "同 ISO 平台至少需 3 张连续有效帧。候选仍需与普通单张对照。"])
        for plateau in iso["plateaus"]:
            report.append(f"- {plateau['first']}–{plateau['last']} 帧，ISO {plateau['iso']}，"
                          f"光照下降 {plateau['light_drop_ev']} EV，`{plateau['status']}`")
    if "comparison" in summary:
        result = summary["comparison"]
        report.extend(["", f"同条件对照仅内置路径有标记候选 `{result['only_internal_candidates']}`。",
                       result["note"]])
    files[2].write_text("\n".join(report) + "\n", encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", type=Path, help="one round of ARW/JPG files")
    parser.add_argument("events", type=Path, help="events.csv")
    parser.add_argument("settings", type=Path, help="settings.json")
    parser.add_argument("--light-csv", type=Path, help="monotonic_s,light_ev measurements")
    parser.add_argument("--output", type=Path, default=Path("interval_metering_output"))
    parser.add_argument("--compare-summary", type=Path, help="matching internal/external summary.json")
    parser.add_argument("--no-preview", action="store_true", help="disable sips preview conversion")
    parser.add_argument("--rawpy", action="store_true", help="also try optional rawpy for ARW")
    args = parser.parse_args(argv)
    args.rawpy_module = None
    if args.rawpy:
        try:
            import rawpy

            args.rawpy_module = rawpy
        except ImportError:
            import sys

            print("rawpy unavailable; falling back to sips preview or EXIF only", file=sys.stderr)
    try:
        settings = load_settings(args.settings)
        events, markers = load_events(args.events, settings)
        light = sorted((number(row["monotonic_s"], "light.monotonic_s"),
                        number(row["light_ev"], "light.light_ev"))
                       for row in load_csv(args.light_csv, ("monotonic_s", "light_ev"))) if args.light_csv else []
        rows = collect(args, settings, markers)
        summary = summarize(rows, events, settings, light)
        if args.compare_summary:
            comparison = json.loads(args.compare_summary.read_text(encoding="utf-8-sig"))
            summary["comparison"] = compare(summary, comparison)
        write_outputs(args.output, rows, summary)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
