from importlib import import_module
from unittest.mock import call, create_autospec

import pytest

Hero = import_module("lab_03-04-05.hero.hero").Hero
HeroClass = import_module("lab_03-04-05.hero.hero_class").HeroClass
create_default_catalog = import_module("lab_03-04-05.item.default_catalog").create_default_catalog
HeroRepository = import_module("lab_03-04-05.storage.hero_repository").HeroRepository
CachingHeroRepository = import_module(
    "lab_03-04-05.storage.caching_hero_repository"
).CachingHeroRepository


def warrior(name):
    catalog = create_default_catalog()
    return (
        Hero.Builder()
        .set_name(name)
        .set_hero_class(HeroClass.WARRIOR)
        .set_starter_kit(HeroClass.WARRIOR.starter_kit(catalog))
        .build()
    )


class TestCachingHeroRepository:
    def test_loads_lazily(self):
        storage = create_autospec(HeroRepository, instance=True)

        CachingHeroRepository(storage)

        assert storage.mock_calls == []

    def test_reads_storage_only_once(self):
        storage = create_autospec(HeroRepository, instance=True)
        hero = warrior("Артур")
        storage.find_all.return_value = [hero]
        cache = CachingHeroRepository(storage)

        first = cache.find_by_name("Артур")
        second = cache.find_by_name("Артур")
        all_heroes = cache.find_all()

        assert first is hero
        assert second is first
        assert all_heroes == [hero]
        storage.find_all.assert_called_once_with()
        storage.find_by_name.assert_not_called()

    def test_caches_empty_storage(self):
        storage = create_autospec(HeroRepository, instance=True)
        storage.find_all.return_value = []
        cache = CachingHeroRepository(storage)

        assert cache.find_by_name("Никто") is None
        assert cache.find_by_name("Никто") is None
        assert cache.find_all() == []
        storage.find_all.assert_called_once_with()

    def test_saves_to_storage_and_updates_cache(self):
        storage = create_autospec(HeroRepository, instance=True)
        original = warrior("Артур")
        storage.find_all.return_value = [original]
        cache = CachingHeroRepository(storage)
        assert cache.find_by_name("Артур") is original
        updated = warrior("Артур")
        updated.add_gold(100)

        cache.save(updated)

        storage.save.assert_called_once_with(updated)
        assert cache.find_by_name("Артур") is updated
        assert cache.find_all() == [updated]
        storage.find_all.assert_called_once_with()

    def test_save_before_read_updates_cache_after_storage(self):
        storage = create_autospec(HeroRepository, instance=True)
        storage.find_all.return_value = []
        cache = CachingHeroRepository(storage)
        hero = warrior("Артур")

        cache.save(hero)

        assert storage.mock_calls == [call.save(hero), call.find_all()]
        assert cache.find_by_name("Артур") is hero
        storage.find_all.assert_called_once_with()

    def test_failed_save_keeps_existing_cache(self):
        storage = create_autospec(HeroRepository, instance=True)
        original = warrior("Артур")
        storage.find_all.return_value = [original]
        cache = CachingHeroRepository(storage)
        assert cache.find_by_name("Артур") is original
        updated = warrior("Артур")
        storage.save.side_effect = OSError("storage unavailable")

        with pytest.raises(OSError, match="storage unavailable"):
            cache.save(updated)

        assert cache.find_by_name("Артур") is original
        storage.save.assert_called_once_with(updated)
        storage.find_all.assert_called_once_with()
