"""Check M3 P1 evidence against optional independently established stock values."""
import argparse
import json
import re
import sys
from pathlib import Path

FIELDS = (
    "root_selection owner_generation widget_generation manager_vptr_offset "
    "mode category page row save_candidate tabs pages rows "
    "category_cache page_cache row_cache"
).split()
BITS = (1, 2, 4, 8, 2, 2, 2, 2, 2, 4, 4, 4, 4, 4, 4)
P2 = {
    "star_source_copy_task": "no_verified_RTOS_RAM_or_same_frame",
    "camshadow_tables_lengths_services": "no_verified_RTOS_snapshot_or_record_generation",
    "pga_alias_routes": "no_verified_RTOS_RAM_or_consumer_pairing",
    "bulb14_g_g2_and_capture": "no_verified_RTOS_RAM_or_capture_generation",
    "q_lenr_records": "no_verified_RTOS_snapshot_or_menu_commit_trace",
    "e26_capture_notify_readback": "no_model_generation_or_paired_trace",
    "e26_media_flush": "no_synchronized_media_snapshot_or_paired_trace",
    "stage3_record_metadata": "no_verified_record_index",
    "stage3_mode0": "no_early_snapshot",
    "stage3_power_and_settingmenu_calls": "no_authorized_trace",
}
TAGS = {
    "M3_BEGIN", "M3_STOCK_PRE", "M3_HEARTBEAT", "M3_SAMPLE",
    "M3_DROP", "M3_STOCK_POST", "M3_END_READ_ONLY", "M3_STOP", "M3_UNCONFIRMED",
}
TOKEN = re.compile(r"[0-9a-f]{8}")
DECIMAL = re.compile(r"0|[1-9][0-9]{0,9}")


def number(token, base=10):
    pattern = TOKEN if base == 16 else DECIMAL
    if not pattern.fullmatch(token) or (value := int(token, base)) > 0xFFFFFFFF:
        raise ValueError("invalid number")
    return value


ACTIONS = ("preview", "menu", "direction", "fullscreen_enter",
           "fullscreen_return", "cancel", "half_press", "release")
MIN_HEARTBEATS = 8


def check(log, expected=None, action_table=None):
    expected = expected or {}
    unknown = dict(P2)
    observations = []
    errors, gaps, tags = [], [], []
    run_identity = None
    last_tick = begin_tick = drops = heartbeats = 0
    window_sample = False
    last_heartbeat = None
    counts = (0, 0)
    for index, line in enumerate(log.splitlines()):
        try:
            if len(line) >= 255 or (tags and tags[-1] in {"M3_STOP", "M3_END_READ_ONLY", "M3_UNCONFIRMED"}):
                raise ValueError("record size or record after terminal")
            tag, version, run, seq, tick, clock, span, epoch, valid, data = line.split(" ")
            identity = (number(run, 16), number(epoch))
            t, duration, mask = map(number, (tick, span, valid))
            if tag not in TAGS or version != "1" or clock != "linux_cs":
                raise ValueError("header")
            if number(seq) != index or t < last_tick or duration > t:
                raise ValueError("sequence or clock")
            if index == 0:
                if tag != "M3_BEGIN":
                    raise ValueError("missing begin")
                run_identity, begin_tick = identity, t
            if identity != run_identity:
                raise ValueError("identity changed")
            last_tick = t
            if tag == "M3_SAMPLE":
                if last_heartbeat is None or "M3_STOCK_POST" in tags or t-duration < last_heartbeat:
                    raise ValueError("sample outside window")
                items = data.split(",")
                if (len(items) != len(FIELDS) or not mask & 1 or mask > 15 or duration >= 25 or
                        bool(mask & 2) != (counts[0] == 1) or bool(mask & 4) != (counts[1] == 1)):
                    raise ValueError("sample validity disagrees with locator or schema")
                observed = {}
                for field, bit, token in zip(FIELDS, BITS, items):
                    value = number(token, 16 if field == "manager_vptr_offset" else 10)
                    if mask & bit:
                        if (field.endswith("_generation") or field == "manager_vptr_offset") and not value:
                            raise ValueError("missing candidate ID or module offset")
                        if field == "root_selection" and not 1 <= value <= 6:
                            raise ValueError("root selection out of range")
                        if field == "save_candidate" and value > 255:
                            raise ValueError("save candidate out of range")
                        observed[field] = value
                    elif value:
                        raise ValueError("invalid field contains data")
                if not window_sample and t-last_heartbeat > 100:
                    gaps.append("first sample more than one second after heartbeat")
                observations.append((t-duration, t, observed))
                window_sample = True
            elif tag == "M3_HEARTBEAT":
                if "M3_STOCK_PRE" not in tags or "M3_STOCK_POST" in tags or duration:
                    raise ValueError("heartbeat outside acquisition")
                if last_heartbeat is None:
                    if t-begin_tick > 2000:
                        gaps.append("first heartbeat exceeded 20 seconds")
                else:
                    if not window_sample:
                        gaps.append("heartbeat window without valid sample")
                    if not 1000 <= t-last_heartbeat <= 2000:
                        gaps.append("heartbeat interval outside 10–20 seconds")
                counts = tuple(map(number, data.split(",")))
                if len(counts) != 2:
                    raise ValueError("candidate counts")
                last_heartbeat, window_sample = t, False
                heartbeats += 1
            elif tag == "M3_DROP":
                if last_heartbeat is None or "M3_STOCK_POST" in tags or data not in {"overrun", "unstable"}:
                    raise ValueError("drop marker")
                drops += 1
            elif tag == "M3_UNCONFIRMED":
                if tags != ["M3_BEGIN"] or duration or data not in {
                    "smaps_unavailable", "vmflags_unavailable"
                }:
                    raise ValueError("invalid capability downgrade")
                gaps.append(data)
            elif tag == "M3_STOP":
                errors.append("stop " + data)
            else:
                required = {
                    "M3_BEGIN": (0, "P1"), "M3_STOCK_PRE": (1, "root,event,render"),
                    "M3_STOCK_POST": (1, "root,event,render"), "M3_END_READ_ONLY": (0, "normal"),
                }
                if (mask, data) != required[tag] or duration or tag in tags:
                    raise ValueError("boundary marker")
                if tag == "M3_STOCK_PRE" and tags != ["M3_BEGIN"]:
                    raise ValueError("preflight order")
                if tag == "M3_STOCK_POST":
                    if not 15000 <= t-begin_tick <= 15500:
                        raise ValueError("completion outside deadline")
                    if heartbeats < MIN_HEARTBEATS or not window_sample or t-last_heartbeat > 2000:
                        gaps.append("missing heartbeat or final sample coverage")
                if tag == "M3_END_READ_ONLY" and (tags[-1] != "M3_STOCK_POST" or t-begin_tick > 15500):
                    raise ValueError("finish order or deadline")
            if tag not in {"M3_SAMPLE", "M3_STOCK_PRE", "M3_STOCK_POST"} and mask:
                raise ValueError("unexpected validity bits")
            tags.append(tag)
        except (ValueError, IndexError) as error:
            errors.append(f"line {index + 1} {error}")
            break
    clean = tags[-2:] in (["M3_STOCK_POST", "M3_END_READ_ONLY"], ["M3_BEGIN", "M3_UNCONFIRMED"])
    if not clean or not log.endswith("\n"):
        errors.append("missing clean terminal markers")
    action_coverage = {}
    action_observations = []
    if action_table is None:
        gaps.append("missing independent action windows")
    else:
        identity, windows = action_table
        if identity != run_identity:
            errors.append("action table identity mismatch")
        previous_end = begin_tick-1
        for name, begin, end in windows:
            if not previous_end < begin <= end <= last_tick:
                errors.append(f"invalid action interval {name}")
            previous_end = end
            samples = [values for a, b, values in observations if begin <= a <= b <= end]
            # Root is always sampled. Require a view owner for menu actions.
            bit_field = "mode" if name in ACTIONS[1:6] else "root_selection"
            action_coverage[name] = any(bit_field in values for values in samples)
            if not action_coverage[name]:
                gaps.append(f"missing action evidence {name}")
            action_observations.append((name, samples))
    all_observed = {field for _, _, values in observations for field in values}
    field_status = {}
    for name in FIELDS:
        if name not in all_observed:
            unknown[name] = "no_valid_sample"
        elif name.endswith("_generation"):
            unknown[name] = "run_local_candidate_label"
        elif name not in expected:
            unknown[name] = "no_independent_stock_baseline"
        else:
            required = [samples for action, samples in action_observations
                        if name == "root_selection" or action in ACTIONS[1:6]]
            observations_by_action = [
                {values[name] for values in samples if name in values} for samples in required
            ]
            if any(values.difference(expected[name]) for values in observations_by_action):
                errors.append(f"stock baseline conflict {name}")
                field_status[name] = "failed"
            elif required and all(observations_by_action):
                field_status[name] = "stock"
            else:
                unknown[name] = "missing_valid_action_sample"
    if errors or gaps:
        field_status = {name: "unconfirmed" if status == "stock" else status
                        for name, status in field_status.items()}
    return {
        "run": "failed" if errors else "unconfirmed" if gaps else "pass",
        "errors": errors, "gaps": gaps, "drops": drops, "heartbeats": heartbeats,
        "actions": action_coverage, "fields": field_status, "unconfirmed": unknown,
    }


def parse_actions(data):
    if not isinstance(data, dict) or set(data) != {"run", "epoch", "windows"}:
        raise ValueError("action table requires run, epoch and windows")
    windows = data["windows"]
    if not isinstance(windows, list) or len(windows) != len(ACTIONS):
        raise ValueError("action table requires every key action")
    parsed = []
    for name, item in zip(ACTIONS, windows):
        if (not isinstance(item, dict) or set(item) != {"action", "begin", "end"} or
                item["action"] != name):
            raise ValueError("action entries must be in prescribed order")
        parsed.append((name, number(str(item["begin"])), number(str(item["end"]))))
    return (number(str(data["run"]), 16), number(str(data["epoch"]))), parsed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--actions", type=Path)
    args = parser.parse_args()
    try:
        expected = json.loads(args.baseline.read_text()) if args.baseline else {}
        if not isinstance(expected, dict) or any(
            field not in FIELDS or field.endswith("_generation") or
            not isinstance(values, list) or not values or
            any(type(value) is not int or not 0 <= value <= 0xFFFFFFFF for value in values)
            for field, values in expected.items()
        ):
            raise ValueError("baseline must map comparable P1 fields to nonempty lists of integers")
        actions = parse_actions(json.loads(args.actions.read_text())) if args.actions else None
        result = check(args.log.read_text(), expected, actions)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    return {"pass": 0, "failed": 1, "unconfirmed": 2}[result["run"]]


if __name__ == "__main__":
    sys.exit(main())
