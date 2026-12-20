from src.synthetic import generate_structural_series, GROUND_TRUTH_EDGES

def test_generator_is_reproducible_and_has_expected_shape():
    a, truth_a = generate_structural_series(samples=300, seed=9)
    b, truth_b = generate_structural_series(samples=300, seed=9)
    assert a.equals(b)
    assert a.shape == (300, 4)
    assert truth_a == truth_b == GROUND_TRUTH_EDGES
