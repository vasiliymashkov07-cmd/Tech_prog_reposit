from importlib import import_module

import pytest


Dice = import_module("lab_03-04-05.core.dice").Dice


@pytest.fixture(autouse=True)
def isolated_dice():
    """Make each test reproducible without changing the singleton's later state."""
    dice = Dice()
    state = dice._random.getstate()
    dice.reseed(2026)
    try:
        yield dice
    finally:
        dice._random.setstate(state)


class TestDice:
    def test_returns_same_instance(self):
        assert Dice() is Dice()

    def test_rolls_stay_within_bounds(self, isolated_dice):
        for _ in range(100):
            assert 1 <= isolated_dice.roll(1, 6) <= 6

    def test_equal_bounds_return_only_value(self, isolated_dice):
        assert isolated_dice.roll(7, 7) == 7

    def test_handles_certain_outcomes(self, isolated_dice):
        for _ in range(100):
            assert isolated_dice.chance(0.0) is False
            assert isolated_dice.chance(1.0) is True

    def test_picks_only_element(self, isolated_dice):
        element = object()
        assert isolated_dice.pick([element]) is element

    def test_picks_element_from_list(self, isolated_dice):
        options = ["меч", "щит", "посох"]
        for _ in range(100):
            assert isolated_dice.pick(options) in options

    def test_reseed_repeats_sequence(self, isolated_dice):
        isolated_dice.reseed(42)
        first = [isolated_dice.roll(1, 100) for _ in range(10)]
        isolated_dice.reseed(42)
        repeated = [isolated_dice.roll(1, 100) for _ in range(10)]
        assert first == repeated

    def test_next_seed_is_in_range(self, isolated_dice):
        for _ in range(100):
            assert 0 <= isolated_dice.next_seed() < 1_000_000

    def test_reseed_repeats_mixed_operations(self, isolated_dice):
        def sequence():
            return (
                isolated_dice.next_seed(),
                isolated_dice.roll(1, 6),
                isolated_dice.chance(0.5),
                isolated_dice.pick(["меч", "щит", "посох"]),
            )

        isolated_dice.reseed(42)
        first = sequence()
        isolated_dice.reseed(42)
        assert sequence() == first

    def test_roll_with_inverted_bounds_raises(self, isolated_dice):
        with pytest.raises(ValueError):
            isolated_dice.roll(2, 1)

    def test_pick_from_empty_sequence_raises(self, isolated_dice):
        with pytest.raises(IndexError):
            isolated_dice.pick([])
