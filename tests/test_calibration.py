"""A1: cutoffs are calibrated on held-out baseline windows that share no message with the training windows."""
import numpy as np

from core.config import cfg
from core.deviation import calibration_masks, group_cutoffs
from core.features import FEATURE_NAMES, GROUPS
from core.pipeline import evaluate


def test_masks_split_by_time_without_overlap():
    k = 5
    train, hold, calibrated = calibration_masks(96, k)
    assert calibrated
    t_last = np.flatnonzero(train).max()
    h_first = np.flatnonzero(hold).min()
    # window i covers messages i .. i+k-1, so the last training window ends before the first held-out one starts
    assert t_last + k - 1 < h_first
    assert hold.sum() == round(96 * cfg("calibration", "holdout_share"))
    assert not (train & hold).any()


def test_small_baselines_fall_back_to_training_windows():
    train, hold, calibrated = calibration_masks(15, 5)
    assert not calibrated and train.all() and hold.all()


def test_group_cutoffs_hit_the_target_rate_and_respect_the_floor():
    rng = np.random.default_rng(0)
    Z = rng.normal(0, 3, size=(400, len(FEATURE_NAMES)))
    cuts = group_cutoffs(Z)
    assert set(cuts) == set(GROUPS)
    from core.deviation import group_max_abs
    G = group_max_abs(Z)
    for i, g in enumerate(GROUPS):
        rate = float((G[:, i] > cuts[g]).mean())
        assert abs(rate - cfg("calibration", "group_change_rate")) < 0.02
    tiny = group_cutoffs(np.zeros((50, len(FEATURE_NAMES))))
    assert all(v == cfg("deviation", "z_threshold") for v in tiny.values())


def test_evaluate_reports_calibration(prep_a):
    r = evaluate(prep_a, 200, 5, 100)
    sc = r.score
    assert sc.calibrated
    assert sc.n_calibration_windows == round(96 * cfg("calibration", "holdout_share"))
    assert sc.n_reference_windows + sc.n_calibration_windows < 96  # the k - 1 gap windows are used by neither
    assert set(r.deviation.cutoffs) == set(GROUPS)
    # "changed" groups are exactly those beyond their own cutoff
    gs = r.deviation.group_scores()
    assert r.deviation.groups_changed == [g for g in GROUPS if gs[g] > r.deviation.cutoff(g)]
