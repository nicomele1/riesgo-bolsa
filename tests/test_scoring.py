from riesgo_bolsa.scoring import crps_sample, pinball_sample


def test_scores_have_hand_calculated_values() -> None:
    samples = [0.0, 1.0]
    assert crps_sample(samples, 0.0) == 0.25
    assert pinball_sample(samples, 0.0, 0.5) == 0.25
