"""Recount the exported LIBERO-Object results with Python 3.9+ and no packages.

This checks the summary data and its internal consistency. It cannot authenticate
the original trials or detect an omitted peak without the raw recordings.
"""

import csv
import math
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
BUILDS = {"3.3.7": "337", "3.3.0": "330"}
TASKS = (
    "Alphabet soup",
    "Cream cheese",
    "Salad dressing",
    "BBQ sauce",
    "Ketchup",
    "Tomato sauce",
    "Butter",
    "Milk",
    "Chocolate pudding",
    "Orange juice",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(name, count, *columns):
    """Index each row once, with duplicate and partial rows treated as errors."""
    with (DATA / f"{name}.csv").open(newline="", encoding="utf8") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(
            bool(reader.fieldnames) and len(set(reader.fieldnames)) == len(reader.fieldnames),
            f"{name} columns",
        )
        result = {}
        for row in reader:
            require(
                None not in row and None not in row.values(), f"{name} missing or extra cell"
            )
            key = tuple(row[col] for col in columns)
            require(key not in result, f"{name} duplicate {key}")
            result[key] = row
    require(len(result) == count, f"Expected {count} rows in {name}")
    return result


def match(row, **values):
    for key, expected in values.items():
        tag = row.get("case") or row.get("scope") or row.get("group")
        require(row[key] == str(expected), f"{tag} {key} expected {expected}, got {row[key]!r}")


def crossed(row, mm=10, rad=0.2, x="max_move_mm", r="max_turn_rad"):
    return float(row[x]) > mm or float(row[r]) > rad


def check_cases(starts, successes, intervals):
    hits = defaultdict(list)
    totals = Counter()
    for (case, v, _), event in intervals.items():
        a, b = int(event["first_step"]), int(event["last_step"])
        require(
            0 < a <= b < 25 * int(starts[case,]["controls_" + BUILDS[v]]), f"{case} interval"
        )
        first = next((s for s in range(a, b + 1) if s % 25 == 0), "")
        match(event, first_20hz_step=first)
        peak = float(event["episode_peak_mm"])
        require(
            math.isclose(peak, float(successes[case, v]["max_move_mm"]), abs_tol=1e-9)
            and peak > 10,
            f"{case} peak",
        )
        require(
            math.isclose(
                float(event["at_placement_mm"]),
                float(successes[case, v]["end_move_mm"]),
                abs_tol=1e-9,
            ),
            f"{case} endpoint",
        )
        hits[case, v].append(event)
    for task, target in enumerate(TASKS):
        for reset in range(50):
            case = f"t{task:02}-r{reset:02}"
            row = starts[case,]
            match(
                row,
                target=target.lower().replace(" ", "_"),
                placement_changed=int(row["placed_337"] != row["placed_330"]),
            )
            for v, k in BUILDS.items():
                status = row["placed_" + k]
                require(status in ("0", "1"), f"{case} placement")
                controls = int(row["controls_" + k])
                require(1 <= controls <= 280, f"{case} controls")
                again = reset in (3, 16)
                require(row["repeat_matched_" + k] == ("1" if again else ""), f"{case} repeat")
                totals["repeat"] += again
                flags = [
                    row[f + "_" + k]
                    for f in ("disturbed_on_success", "placed_at_1s", "first_lost_ms")
                ]
                if status == "0":
                    require(
                        controls == 280
                        and flags == ["", "", ""]
                        and (case, v) not in successes,
                        f"{case} timeout",
                    )
                    continue
                totals["follow_up"] += again
                disturbed, held, lost = flags
                stats = successes[case, v]
                for key, value in stats.items():
                    if key not in ("case", "mujoco"):
                        require(
                            math.isfinite(float(value)) and float(value) >= 0, f"{case} {key}"
                        )
                for m, n in (
                    ("end_move_mm", "max_move_mm"),
                    ("end_turn_rad", "max_turn_rad"),
                    ("end_tilt_rad", "max_tilt_rad"),
                    ("basket_end_mm", "basket_peak_mm"),
                    ("basket_end_rad", "basket_peak_rad"),
                ):
                    require(
                        float(stats[m]) <= float(stats[n]) + 1e-9, f"{case} {m} exceeds peak"
                    )
                require(stats["followup_crossed"] in ("0", "1"), f"{case} follow-up motion")
                require(
                    disturbed == str(int(crossed(stats))) == str(int((case, v) in hits)),
                    f"{case} motion",
                )
                # In these recordings, every observed loss persisted to the last check.
                require(
                    (held == "1" and not lost)
                    or (held == "0" and int(lost) in range(50, 1001, 50)),
                    f"{case} follow-up",
                )
    require(totals == {"repeat": 40, "follow_up": 36}, "Same-version coverage")
    for key, items in hits.items():
        items.sort(key=lambda row: int(row["first_step"]))
        for field in ("body", "episode_peak_step", "episode_peak_mm", "at_placement_mm"):
            require(len({r[field] for r in items}) == 1, f"{key} conflicting {field}")
        require(
            any(
                int(e["first_step"]) <= int(e["episode_peak_step"]) <= int(e["last_step"])
                for e in items
            ),
            f"{key} peak outside all intervals",
        )
        require(
            all(
                int(items[i - 1]["last_step"]) + 1 < int(current["first_step"])
                for i, current in enumerate(items[1:], start=1)
            ),
            f"{key} overlapping intervals",
        )
    return hits


def check_scope(name, rows, successes, hits, versions, thresholds, tasks, human):
    n = len(rows)
    placements = Counter((r["placed_337"], r["placed_330"]) for r in rows)
    lost, gained = placements["1", "0"], placements["0", "1"]
    pair = tasks[name,]
    match(
        pair,
        starts=n,
        both_yes=placements["1", "1"],
        both_no=placements["0", "0"],
        lost=lost,
        gained=gained,
        changed=lost + gained,
    )
    match(
        human[name,],
        available=n,
        attempted=n,
        missing=0,
        full_state_drift_50ms=n,
        initial_speed_flag=n,
        reproduced=0,
        qualifying_successes=0,
        qualifying_after_speed_filter=0,
        disturbance_rate="NA",
    )
    for v, k in BUILDS.items():
        accepted = [r for r in rows if r["placed_" + k] == "1"]
        samples = [successes[r["case"], v] for r in accepted]
        count = len(accepted)
        held = sum(int(r["placed_at_1s_" + k]) for r in accepted)
        disturbed = sum(crossed(s) for s in samples)
        common = dict(
            basket_count=sum(
                crossed(s, x="basket_peak_mm", r="basket_peak_rad") for s in samples
            ),
            tilt_count=sum(float(s["max_tilt_rad"]) > 0.2 for s in samples),
            hold_basket_count=sum(
                crossed(s, x="hold_basket_mm", r="hold_basket_rad") for s in samples
            ),
            new_after_success_count=sum(
                int(s["followup_crossed"]) for s in samples if not crossed(s)
            ),
            category_terminal=0,
            category_control=0,
            category_physics=0,
            category_unclassified=0,
        )
        observed = seen = 0
        for s in samples:
            periods = hits.get((s["case"], v), [])
            if not periods:
                continue
            observed += len(periods)
            boundaries = sum(bool(e["first_20hz_step"]) for e in periods)
            seen += boundaries
            terminal = crossed(s, x="end_move_mm", r="end_turn_rad")
            common[
                "category_terminal"
                if terminal
                else "category_control"
                if boundaries
                else "category_physics"
            ] += 1
        match(
            pair,
            **{
                column + "_" + k: value
                for column, value in dict(
                    common, placed=count, placed_at_1s=held, disturbed_on_success=disturbed
                ).items()
            },
        )
        match(
            versions[v, name],
            assigned=n,
            attempted=n,
            completed=n,
            D=disturbed,
            C=count - disturbed,
            F=n - count,
            K=0,
            U=0,
            verified_successes=count,
            conclusive_successes=count,
            disturbance_rate=disturbed / count,
            missing_evidence_low=disturbed / count,
            missing_evidence_high=disturbed / count,
            intervals_observed=observed,
            intervals_at_control_boundary=seen,
            intervals_without_control_boundary=observed - seen,
            intervals_unknown_duration=0,
            basket_valid=count,
            tilt_valid=count,
            completed_holds=count,
            placed_after_hold_count=held,
            hold_basket_valid=count,
            new_after_success_valid=count - disturbed,
            **common,
        )
        for mm, rad in product((5, 10, 20), (0.1, 0.2, 0.4)):
            count_d = sum(crossed(s, mm, rad) for s in samples)
            match(
                thresholds[v, name, str(mm), str(rad)],
                assigned=n,
                D=count_d,
                C=count - count_d,
                F=n - count,
                conclusive_successes=count,
                prespecified_primary=(mm, rad) == (10, 0.2),
            )
    print(
        f"{name:21}  {pair['placed_337']:>3}/{n:<3}  {pair['placed_330']:>3}/{n:<3}    {lost:>2}    {gained:>2}    {lost + gained:>2}"
    )


def main():
    starts = table("starts", 500, "case")
    successes = table("successes", 927, "case", "mujoco")
    intervals = table("intervals", 3, "case", "mujoco", "first_step")
    versions = table("versions", 24, "mujoco", "group")
    thresholds = table("thresholds", 216, "mujoco", "group", "movement_mm", "rotation_rad")
    tasks = table("tasks", 12, "scope")
    human = table("human", 12, "scope")
    hits = check_cases(starts, successes, intervals)
    rows = list(starts.values())
    groups = {
        "all": rows,
        "without_task_0": [r for r in rows if not r["case"].startswith("t00-")],
    }
    for i, task in enumerate(TASKS):
        groups[f"{i:02} {task}"] = [r for r in rows if r["case"].startswith(f"t{i:02}-")]
    print("Last three columns count placements only on 3.3.7, only on 3.3.0 and their sum.")
    print("Scope                    3.3.7    3.3.0   337   330   Diff")
    for name, group in groups.items():
        check_scope(name, group, successes, hits, versions, thresholds, tasks, human)
    for v in BUILDS:
        result = versions[v, "all"]
        print(
            f"{v}   Disturbed {result['D']}/{result['conclusive_successes']}   Placed at +1 s {result['placed_after_hold_count']}"
        )
    print(
        "Verified 500 pairs, 927 successes, 216 threshold counts and the replay exclusion totals."
    )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, csv.Error, ZeroDivisionError) as exc:
        print(f"Verification failed — {exc}", file=sys.stderr)
        sys.exit(1)
