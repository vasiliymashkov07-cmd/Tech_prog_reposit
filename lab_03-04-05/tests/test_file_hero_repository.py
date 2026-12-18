from importlib import import_module


Hero = import_module("lab_03-04-05.hero.hero").Hero
HeroClass = import_module("lab_03-04-05.hero.hero_class").HeroClass
catalog_module = import_module("lab_03-04-05.item.default_catalog")
enchantments = import_module("lab_03-04-05.item.enchantment")
Achievement = import_module("lab_03-04-05.progress.achievement").Achievement
FileHeroRepository = import_module("lab_03-04-05.storage.file_hero_repository").FileHeroRepository


class TestFileHeroRepository:
    def test_restores_hero_through_new_repository(self, tmp_path):
        catalog = catalog_module.create_default_catalog()
        file = tmp_path / "heroes.json"
        writer = FileHeroRepository(file, catalog)
        inventory_item = catalog.create(catalog_module.HUNTING_BOW)
        inventory_item.enchant(enchantments.FIERY)
        original = (
            Hero.Builder()
            .set_name("Артур")
            .set_hero_class(HeroClass.WARRIOR)
            .set_starter_kit(HeroClass.WARRIOR.starter_kit(catalog))
            .set_level(2)
            .set_experience(35)
            .set_gold(175)
            .set_inventory([inventory_item])
            .set_achievements([Achievement.FIRST_BLOOD])
            .build()
        )
        original.weapon.enchant(enchantments.SHARP)
        original.armor.enchant(enchantments.STURDY)

        writer.save(original)
        reader = FileHeroRepository(file, catalog_module.create_default_catalog())
        restored = reader.find_by_name("Артур")

        assert restored is not None
        assert restored is not original
        assert restored.name == "Артур"
        assert restored.hero_class == HeroClass.WARRIOR
        assert restored.level == 2
        assert restored.experience == 35
        assert restored.gold == 175
        assert restored.weapon.code == original.weapon.code
        assert restored.armor.code == original.armor.code
        assert restored.weapon.enchantments == (enchantments.SHARP,)
        assert restored.armor.enchantments == (enchantments.STURDY,)
        assert len(restored.inventory) == 1
        assert restored.inventory[0].code == catalog_module.HUNTING_BOW
        assert restored.inventory[0].enchantments == (enchantments.FIERY,)
        assert restored.achievements == (Achievement.FIRST_BLOOD,)

    def test_missing_file_means_empty_storage(self, tmp_path):
        file = tmp_path / "missing.json"
        repository = FileHeroRepository(file, catalog_module.create_default_catalog())

        assert repository.find_all() == []
        assert repository.find_by_name("Артур") is None
        assert not file.exists()
