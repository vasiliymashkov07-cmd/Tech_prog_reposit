from importlib import import_module
from unittest.mock import create_autospec, patch

import pytest

Dice = import_module("lab_03-04-05.core.dice").Dice
Damage = import_module("lab_03-04-05.defense.damage").Damage
DamageHandler = import_module("lab_03-04-05.defense.damage_handler").DamageHandler
ArmorHandler = import_module("lab_03-04-05.defense.armor_handler").ArmorHandler
BarrierHandler = import_module("lab_03-04-05.defense.barrier_handler").BarrierHandler
evasion_module = import_module("lab_03-04-05.defense.evasion_handler")
EvasionHandler = evasion_module.EvasionHandler


class TestBarrierHandler:
    @pytest.mark.parametrize(
        ("incoming", "absorbed", "remaining"),
        [(0, 0, 0), (10, 10, 0), (29, 29, 0), (30, 30, 0),
         (31, 30, 1), (40, 30, 10)],
    )
    def test_handles_damage_boundaries(self, incoming, absorbed, remaining):
        barrier = BarrierHandler(30)
        damage = Damage(incoming)

        barrier.handle(damage)

        assert damage.absorbed == absorbed
        assert damage.amount == remaining
        assert damage.evaded is False

    def test_spends_capacity_across_hits(self):
        barrier = BarrierHandler(30)
        first, second, third = Damage(20), Damage(20), Damage(20)

        for damage in (first, second, third):
            barrier.handle(damage)

        assert (first.absorbed, first.amount) == (20, 0)
        assert (second.absorbed, second.amount) == (10, 10)
        assert (third.absorbed, third.amount) == (0, 20)


class TestEvasionHandler:
    def test_evades_and_stops_chain(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = True
        next_handler = create_autospec(DamageHandler, instance=True)
        handler = EvasionHandler(0.3)
        handler.set_next(next_handler)
        damage = Damage(40)

        with patch.object(evasion_module, "Dice", return_value=dice) as singleton:
            handler.handle(damage)

        singleton.assert_called_once_with()
        dice.chance.assert_called_once_with(0.3)
        assert damage.amount == 0
        assert damage.evaded is True
        assert next_handler.mock_calls == []

    def test_forwards_same_damage_when_roll_fails(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.return_value = False
        next_handler = create_autospec(DamageHandler, instance=True)
        handler = EvasionHandler(0.3)
        handler.set_next(next_handler)
        damage = Damage(40)

        with patch.object(evasion_module, "Dice", return_value=dice) as singleton:
            handler.handle(damage)

        singleton.assert_called_once_with()
        dice.chance.assert_called_once_with(0.3)
        assert damage.amount == 40
        assert damage.evaded is False
        next_handler.handle.assert_called_once_with(damage)
        assert next_handler.handle.call_args.args[0] is damage


class TestFullDamageChain:
    def test_evasion_then_armor_then_barrier(self):
        dice = create_autospec(Dice, instance=True)
        dice.chance.side_effect = [True, False, False]
        evasion = EvasionHandler(0.3)
        armor = ArmorHandler(0.5)
        barrier = BarrierHandler(30)
        evasion.set_next(armor).set_next(barrier)
        evaded, first_hit, second_hit = Damage(100), Damage(100), Damage(100)

        with patch.object(evasion_module, "Dice", return_value=dice) as singleton:
            evasion.handle(evaded)
            evasion.handle(first_hit)
            evasion.handle(second_hit)

        assert singleton.call_count == 3
        assert dice.chance.call_count == 3
        assert all(call.args == (0.3,) for call in dice.chance.call_args_list)
        assert (evaded.evaded, evaded.absorbed, evaded.amount) == (True, 0, 0)
        # 100 -> 50 от брони -> 20 после барьера; уклонение его не потратило.
        # Если поставить барьер перед броней, останется 35, а не 20.
        assert (first_hit.evaded, first_hit.absorbed, first_hit.amount) == (False, 30, 20)
        assert (second_hit.evaded, second_hit.absorbed, second_hit.amount) == (False, 0, 50)
