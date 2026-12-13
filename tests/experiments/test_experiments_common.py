import argparse
import math
import pathlib

import numpy as np

from experiments import common


def test_log_writes_the_line_to_stderr(capsys):
    common.log("wall time 1.0 s")
    out = capsys.readouterr()
    assert out.out == ""
    assert out.err == "wall time 1.0 s\n"


def test_clean_makes_numpy_json_ready_and_records_undefined_paths():
    warnings: list = []
    out = common.clean({"a": np.float64(1.5), "b": (np.int64(2), np.bool_(True)),
                        "c": [math.nan, math.inf], 3: "x"}, warnings)
    assert out == {"a": 1.5, "b": [2, True], "c": [None, None], "3": "x"}
    assert type(out["a"]) is float and type(out["b"][0]) is int and type(out["b"][1]) is bool
    assert warnings == ["result.c[0]", "result.c[1]"]


def test_nanmean_skips_nan_and_is_nan_where_nothing_is_left():
    assert common.nanmean([1.0, math.nan, 3.0]) == 2.0
    assert type(common.nanmean([1.0, 3.0])) is float
    assert math.isnan(common.nanmean([math.nan, math.nan]))
    assert math.isnan(common.nanmean([]))
    cols = common.nanmean([[1.0, math.nan], [3.0, math.nan]], axis=0)
    assert cols[0] == 2.0 and math.isnan(cols[1])


def test_ratio_is_nan_unless_the_denominator_is_positive():
    assert common.ratio(3, 4) == 0.75
    assert math.isnan(common.ratio(1.0, 0.0))
    assert math.isnan(common.ratio(1.0, -2.0))


def test_summary_is_mean_and_sample_sd_over_the_finite_values():
    s = common.summary([1, 2, 3, 4, 5])
    assert s == {"mean": 3.0, "sd": np.std([1, 2, 3, 4, 5], ddof=1), "values": [1.0, 2.0, 3.0, 4.0, 5.0]}
    s = common.summary([11, 12, math.nan, 14, 15])
    assert s["mean"] == 13.0 and s["sd"] == np.std([11, 12, 14, 15], ddof=1)
    assert math.isnan(s["values"][2])
    one = common.summary([2.0])
    assert one["mean"] == 2.0 and math.isnan(one["sd"])
    none = common.summary([])
    assert math.isnan(none["mean"]) and math.isnan(none["sd"]) and none["values"] == []


def test_nan_reads_a_stored_null_as_nan():
    assert math.isnan(common.nan(None))
    assert common.nan(2) == 2.0 and type(common.nan(2)) is float


def _seconds(task: tuple) -> dict:
    return {"arm": task[0], "seed": task[1], "seconds": 0.5}


def test_run_pool_keeps_the_task_order_in_one_process_and_in_a_pool(capsys):
    tasks = [("base", 0, None), ("exit", 0, None), ("base", 1, None)]
    want = [_seconds(t) for t in tasks]
    assert common.run_pool(_seconds, tasks, 1, 0.0) == want
    assert capsys.readouterr().err.splitlines() == [
        "base seed 0: 0.5 s", "exit seed 0: 0.5 s", "base seed 1: 0.5 s"]
    assert common.run_pool(_seconds, tasks, 2, 0.0) == want
    lines = capsys.readouterr().err.splitlines()
    assert [line.split(" (")[0] for line in lines] == [
        "base seed 0: 0.5 s", "exit seed 0: 0.5 s", "base seed 1: 0.5 s"]
    assert all(line.endswith(" s elapsed)") for line in lines)


def test_add_common_args_declares_quick_workers_and_out():
    parser = argparse.ArgumentParser()
    common.add_common_args(parser)
    args = parser.parse_args([])
    assert (args.quick, args.workers, args.out) == (False, 1, pathlib.Path("results"))
    args = parser.parse_args(["--quick", "--workers", "2", "--out", "x"])
    assert (args.quick, args.workers, args.out) == (True, 2, pathlib.Path("x"))
    assert [a.dest for a in parser._actions[1:]] == ["quick", "workers", "out"]
