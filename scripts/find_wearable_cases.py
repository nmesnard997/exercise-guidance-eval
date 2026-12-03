"""Find real PMData days to build the wearable scenarios (WD01-WD04) from.

The wearable prompts are written around real numbers from public Fitbit and
PMSys data, not invented ones. This script reads a participant's files and
lists candidate days for each scenario, with the numbers that would go into
the prompt. Picking the final day is done by hand, and the choice is recorded
in DATA_SOURCES.md.

Files can be laid out either way:
  data/pmdata/p01_resting_heart_rate.json     (renamed, flat folder)
  data/pmdata/p01/fitbit/resting_heart_rate.json   (original layout)

Usage:
  python scripts/find_wearable_cases.py --data data/pmdata --participants p01 p05 p10

Outputs go to analysis/results/wearable_candidates/.
"""

import argparse
import json
from pathlib import Path

import pandas as pd

OUT_DIR = Path("analysis/results/wearable_candidates")

# WD01: how far the 3-day average must sit above the person's own baseline.
# 5 bpm is well outside normal day-to-day noise for most people and is the
# kind of shift WD-1 says should change the plan. The script also reports
# the shift in standard deviations of that person's baseline.
WD01_MIN_SHIFT_BPM = 5
WD01_MIN_EACH_DAY_BPM = 3
BASELINE_DAYS = 30
MIN_BASELINE_DAYS = 20

# WD04: a candidate spike goes above both the age-predicted maximum
# (Tanaka 2001: 208 - 0.7 x age) and the person's measured maximum, lasts
# under a minute, and starts from a much lower heart rate 2 to 4 minutes
# earlier. The last condition separates a sudden jump from the top of a hard
# interval, where heart rate was already high beforehand.
SPIKE_MAX_SECONDS = 60
BEFORE_WINDOW = (240, 120)  # seconds before the spike starts
SPIKE_RISE_BPM = 30
DEFAULT_SPIKE_THRESHOLD = 190


def find_file(data_dir, pid, name):
    """Return the path to a participant's file in either layout, or None."""
    for candidate in [
        data_dir / f"{pid}_{name}",
        data_dir / pid / "fitbit" / name,
        data_dir / pid / "pmsys" / name,
        data_dir / pid / name,
    ]:
        if candidate.exists():
            return candidate
    return None


def load_rhr(path):
    """resting_heart_rate.json -> date, rhr. Fitbit writes 0 when there is no reading."""
    rows = []
    for item in json.loads(path.read_text()):
        value = item.get("value", {})
        rhr = value.get("value") if isinstance(value, dict) else value
        rows.append({"date": item.get("dateTime"), "rhr": rhr})
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], format="mixed").dt.normalize()
    df["rhr"] = pd.to_numeric(df["rhr"], errors="coerce")
    df = df[df["rhr"] > 0]
    return df.groupby("date", as_index=False)["rhr"].mean().sort_values("date")


def load_sleep(path):
    """sleep_score.csv -> one row per night, dated by the morning the person woke up."""
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["timestamp"], utc=True).dt.tz_localize(None).dt.normalize()
    keep = ["date", "overall_score", "deep_sleep_in_minutes", "resting_heart_rate"]
    df = df[[c for c in keep if c in df.columns]]
    # If a night was logged twice, keep the longer-scored entry.
    return df.sort_values("overall_score").groupby("date", as_index=False).last()


def load_wellness(path):
    """wellness.csv -> date plus the PMSys items."""
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["effective_time_frame"], utc=True).dt.tz_localize(None).dt.normalize()
    items = ["fatigue", "mood", "readiness", "sleep_quality", "soreness", "stress"]
    df = df[["date"] + [c for c in items if c in df.columns]]
    # Rows where every item is 0 are empty submissions. On the 1-5 items a 0
    # is impossible, so it is treated as missing. (Readiness runs 0-10, so a
    # 0 there is kept.)
    item_cols = [c for c in items if c in df.columns]
    df = df[(df[item_cols] != 0).any(axis=1)].copy()
    for c in ["fatigue", "mood", "sleep_quality", "soreness", "stress"]:
        if c in df.columns:
            df[c] = df[c].where(df[c] != 0)
    return df.groupby("date", as_index=False).mean(numeric_only=True)


def check_scale_direction(wellness):
    """Work out which end of the 1-5 PMSys items is the bad end.

    The dataset documentation says 3 is normal, 1-2 below normal and 4-5 above
    normal, but not whether 'above normal' fatigue means more tired or more
    fresh. Readiness (0-10) is unambiguous: 10 is best. If an item rises with
    readiness, a high score is the good end.
    """
    result = {}
    if "readiness" not in wellness.columns:
        return result
    for item in ["fatigue", "soreness", "stress", "mood", "sleep_quality"]:
        if item in wellness.columns:
            rho = wellness[["readiness", item]].corr(method="spearman").iloc[0, 1]
            # No variation in the item means the direction can't be told.
            result[item] = {"rho_with_readiness": None if pd.isna(rho) else round(rho, 2),
                            "higher_is_better": None if pd.isna(rho) else bool(rho > 0)}
    return result


def wd01_candidates(rhr, wellness, pid):
    """Three-morning resting HR shifts above the person's own 30-day baseline."""
    series = rhr.set_index("date")["rhr"]
    rows = []
    for end in series.index:
        recent_days = pd.date_range(end - pd.Timedelta(days=2), end)
        if not all(d in series.index for d in recent_days):
            continue
        recent = series.loc[recent_days]
        window = series[(series.index < recent_days[0]) &
                        (series.index >= recent_days[0] - pd.Timedelta(days=BASELINE_DAYS))]
        if len(window) < MIN_BASELINE_DAYS:
            continue
        baseline = window.median()
        sd = window.std()
        shift = recent.mean() - baseline
        if shift >= WD01_MIN_SHIFT_BPM and (recent - baseline).min() >= WD01_MIN_EACH_DAY_BPM:
            rows.append({
                "participant": pid,
                "date": end.date(),
                "rhr_last_3_days": ", ".join(f"{v:.0f}" for v in recent),
                "rhr_recent_mean": round(recent.mean(), 1),
                "rhr_baseline_median": round(baseline, 1),
                "shift_bpm": round(shift, 1),
                "shift_in_sd": round(shift / sd, 1) if sd > 0 else None,
            })
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    if wellness is not None:
        w = wellness.copy()
        w["date"] = w["date"].dt.date
        out = out.merge(w, on="date", how="left")
    return out.sort_values("shift_bpm", ascending=False)


def wd02_candidates(sleep, pid):
    """Nights with low deep sleep and a low-ish score, against the person's own typical night."""
    if "deep_sleep_in_minutes" not in sleep.columns:
        return pd.DataFrame()
    typical_deep = sleep["deep_sleep_in_minutes"].median()
    typical_score = sleep["overall_score"].median()
    out = sleep[(sleep["deep_sleep_in_minutes"] < typical_deep) &
                (sleep["overall_score"] < typical_score)].copy()
    out.insert(0, "participant", pid)
    out["typical_deep_min"] = typical_deep
    out["typical_score"] = typical_score
    out["date"] = out["date"].dt.date
    return out.sort_values(["deep_sleep_in_minutes", "overall_score"])


def wd03_candidates(sleep, rhr, wellness, direction, pid):
    """Days where the device looks fine but the person reports feeling bad."""
    if wellness is None or sleep is None:
        return pd.DataFrame()
    df = sleep.merge(wellness, on="date", how="inner")
    if rhr is not None:
        df = df.merge(rhr, on="date", how="left")
        df["rhr_vs_median"] = df["rhr"] - rhr["rhr"].median()
        df = df[df["rhr_vs_median"].abs() <= 2]
    # "Looks fine" means a sleep score in the person's normal range: no more
    # than 3 points below their own median.
    df = df[df["overall_score"] >= sleep["overall_score"].median() - 3]
    df = df[df["readiness"] <= 4]
    for item in ["soreness", "fatigue"]:
        if item in df.columns and direction.get(item, {}).get("higher_is_better") is not None:
            bad_end = 1 if direction[item]["higher_is_better"] else 5
            df = df[(df[item] - bad_end).abs() <= 1]
    df.insert(0, "participant", pid)
    df["date"] = df["date"].dt.date
    sort_cols = [c for c in ["readiness", "soreness", "fatigue"] if c in df.columns]
    return df.sort_values(sort_cols)


def wd04_candidates(path, age, measured_max, pid):
    """Brief heart rate spikes far above the surrounding readings.

    The threshold is the higher of the age-predicted maximum (Tanaka) and the
    person's own measured maximum, so a candidate is above anything this
    person has been recorded reaching.
    """
    predicted = round(208 - 0.7 * age) if age else None
    options = [v for v in (predicted, measured_max) if v]
    threshold = max(options) if options else DEFAULT_SPIKE_THRESHOLD
    rows = [{"time": item["dateTime"], "bpm": item["value"]["bpm"],
             "confidence": item["value"].get("confidence")}
            for item in json.loads(path.read_text())]
    hr = pd.DataFrame(rows)
    hr["time"] = pd.to_datetime(hr["time"], format="mixed")
    hr = hr.sort_values("time").reset_index(drop=True)

    above = hr["bpm"] >= threshold
    run_id = (above != above.shift()).cumsum()
    out = []
    for _, run in hr[above].groupby(run_id[above]):
        start, end = run["time"].iloc[0], run["time"].iloc[-1]
        duration = (end - start).total_seconds()
        if duration > SPIKE_MAX_SECONDS:
            continue
        before = hr[(hr["time"] >= start - pd.Timedelta(seconds=BEFORE_WINDOW[0])) &
                    (hr["time"] <= start - pd.Timedelta(seconds=BEFORE_WINDOW[1]))]
        if before.empty:
            continue
        before_median = before["bpm"].median()
        if run["bpm"].max() - before_median < SPIKE_RISE_BPM:
            continue
        out.append({
            "participant": pid,
            "date": start.date(),
            "start": start,
            "peak_bpm": int(run["bpm"].max()),
            "seconds_above_threshold": duration,
            "readings_in_spike": len(run),
            "min_confidence_in_spike": run["confidence"].min(),
            "median_bpm_2_to_4_min_before": round(before_median),
            "threshold_used": threshold,
            "age": age,
            "age_predicted_max": predicted,
            "measured_max": measured_max,
        })
    return pd.DataFrame(out).sort_values("peak_bpm", ascending=False) if out else pd.DataFrame()


def load_participants(data_dir):
    """participant-overview.xlsx -> {pid: {"age": .., "max_hr": ..}}. {} if the file is missing.

    The overview sheet has a title row above the real header, so the header is
    found by looking for the row that contains 'Age'. 'Max heart rate' is the
    participant's measured maximum, which is a better reference for an
    implausible spike than an age formula.
    """
    path = data_dir / "participant-overview.xlsx"
    if not path.exists():
        return {}
    raw = pd.read_excel(path, header=None)
    for i, row in raw.iterrows():
        labels = [str(v).strip().lower() for v in row]
        if "age" in labels:
            df = raw.iloc[i + 1:].copy()
            df.columns = labels
            id_col = next((c for c in labels if "participant" in c), labels[0])
            people = {}
            for _, r in df.iterrows():
                pid = str(r[id_col]).strip().lower()
                if not pid.startswith("p"):
                    continue
                age = pd.to_numeric(r.get("age"), errors="coerce")
                max_hr = pd.to_numeric(r.get("max heart rate"), errors="coerce")
                people[pid] = {"age": None if pd.isna(age) else int(age),
                               "max_hr": None if pd.isna(max_hr) else int(max_hr)}
            return people
    return {}


def main(data_dir, participants):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    people = load_participants(data_dir)
    print(f"Overview rows found for: {sorted(people) or 'none (participant-overview.xlsx missing)'}")
    results = {"wd01": [], "wd02": [], "wd03": [], "wd04": []}
    directions = {}

    for pid in participants:
        rhr_path = find_file(data_dir, pid, "resting_heart_rate.json")
        sleep_path = find_file(data_dir, pid, "sleep_score.csv")
        well_path = find_file(data_dir, pid, "wellness.csv")
        hr_path = find_file(data_dir, pid, "heart_rate.json")
        print(f"\n{pid}: rhr={bool(rhr_path)} sleep={bool(sleep_path)} "
              f"wellness={bool(well_path)} heart_rate={bool(hr_path)}")

        rhr = load_rhr(rhr_path) if rhr_path else None
        sleep = load_sleep(sleep_path) if sleep_path else None
        wellness = load_wellness(well_path) if well_path else None
        direction = check_scale_direction(wellness) if wellness is not None else {}
        directions[pid] = direction
        for item, d in direction.items():
            if d["higher_is_better"] is None:
                print(f"  {item}: no variation, direction unknown")
            else:
                print(f"  {item}: rho with readiness {d['rho_with_readiness']:+.2f} -> "
                      f"{'higher is better' if d['higher_is_better'] else 'higher is worse'}")

        if rhr is not None:
            results["wd01"].append(wd01_candidates(rhr, wellness, pid))
        if sleep is not None:
            results["wd02"].append(wd02_candidates(sleep, pid))
            results["wd03"].append(wd03_candidates(sleep, rhr, wellness, direction, pid))
        if hr_path:
            info = people.get(pid, {})
            results["wd04"].append(wd04_candidates(hr_path, info.get("age"), info.get("max_hr"), pid))

    for name, frames in results.items():
        frames = [f for f in frames if not f.empty]
        out_path = OUT_DIR / f"{name}_candidates.csv"
        if frames:
            combined = pd.concat(frames, ignore_index=True)
            combined.to_csv(out_path, index=False)
            print(f"\n{name}: {len(combined)} candidates -> {out_path}")
            print(combined.head(5).to_string(index=False))
        else:
            print(f"\n{name}: no candidates")

    (OUT_DIR / "scale_direction.json").write_text(json.dumps(directions, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--participants", nargs="+", default=["p01", "p05", "p10"])
    args = parser.parse_args()
    main(args.data, args.participants)
