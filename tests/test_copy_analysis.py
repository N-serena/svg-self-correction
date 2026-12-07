"""Step 10d: the copy analysis on hand-made rows with known answers."""
import pytest

from copy_analysis import analyse, by_country, paired, summary
from groundtruth import load_countries

SPECS = {c["name"]: c for c in load_countries()}


def row(cond, call_type, country, sample, iou, thinking=0):
    return {"condition": cond, "call_type": call_type, "country": country, "sample": sample, "round": 0,
            "iou": iou, "valid": True, "svg": None, "hd95": 0.1, "thinking_tokens": thinking}


COPIES = [row("C7", "copy", "Poland", 0, 0.9), row("C7", "copy", "Poland", 1, 0.8),
          row("C7", "copy", "Chad", 0, 0.95)]
MEMORY = [row("C0", "draw", "Poland", 0, 0.6, 0), row("C0", "draw", "Poland", 1, 0.9, 500),
          row("C0", "draw", "Chad", 0, 0.7, None),   # older log: thinking not recorded
          row("C0", "draw", "Chad", 1, 0.5),         # no copy for this trial
          row("C0", "judge", "Poland", 0, None),     # judge rows are not drawings
          row("C1", "revise", "Poland", 0, 0.1)]


def test_paired_matches_trials_and_reads_thinking():
    p = paired(COPIES, MEMORY, SPECS).sort_values(["country", "sample"]).reset_index(drop=True)
    assert list(zip(p["country"], p["sample"])) == [("Chad", 0), ("Poland", 0), ("Poland", 1)]
    assert p["diff"].tolist() == pytest.approx([0.25, 0.3, -0.1])
    assert p["memory_thought"].tolist() == [None, False, True]
    assert p.loc[1, "cell"] == f"{SPECS['Poland']['familiarity']} / {SPECS['Poland']['shape']}"


def test_by_country_sorts_by_copy():
    c = by_country(paired(COPIES, MEMORY, SPECS))
    assert c["country"].tolist() == ["Poland", "Chad"]
    poland = c.iloc[0]
    assert (poland["copy"], poland["memory"], poland["diff"]) == pytest.approx((0.85, 0.75, 0.1))
    assert poland["worst_copy"] == 0.8 and poland["samples"] == 2 and poland["memory_thought"] == 1


def test_summary_splits_by_memory_thinking():
    s = summary(paired(COPIES, MEMORY, SPECS)).set_index("group")
    assert s.loc["all", "countries"] == 2 and s.loc["all", "diff"] == pytest.approx((0.1 + 0.25) / 2)
    assert s.loc["memory didn't think", "trials"] == 1 and s.loc["memory didn't think", "diff"] == pytest.approx(0.3)
    assert s.loc["memory thought", "trials"] == 1 and s.loc["memory thought", "diff"] == pytest.approx(-0.1)
    assert s["trials"].sum() >= 3  # cell groups follow the split groups


def test_analyse_writes_tables_and_figures(tmp_path):
    analyse(COPIES, MEMORY, SPECS, tmp_path, "test-model")
    for name in ("copy_trials.csv", "copy_by_country.csv", "copy_summary.csv", "fig_copy_vs_memory.png",
                 "fig_copy_worst.png"):
        assert (tmp_path / name).exists(), name
