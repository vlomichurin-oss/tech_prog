from __future__ import annotations

from lab04.combat.battle_report import BattleReport
from lab04.hero.hero import DAMAGE_PER_LEVEL, Hero
from lab04.item.armor import Armor
from lab04.item.bow import Bow
from lab04.item.item import Item
from lab04.item.staff import Staff
from lab04.item.weapon import Weapon
from lab04.world.expedition_report import ExpeditionReport

from . import dto


class GameMapper:
    def __init__(self, game):
        self.game = game

    def item(self, item: Item) -> dto.ItemResponse:
        damage = item.damage if isinstance(item, Weapon) else None
        min_damage = item._min_damage if isinstance(item, Staff) else damage
        max_damage = item._max_damage if isinstance(item, Staff) else damage
        return dto.ItemResponse(
            code=item.code, name=item.name,
            type="weapon" if isinstance(item, Weapon) else "armor",
            description=item.description, price=item.price,
            sell_price=self.game.sell_price(item), damage=damage,
            min_damage=min_damage, max_damage=max_damage,
            critical_chance=item._critical_chance if isinstance(item, Bow) else None,
            defense=item.defense if isinstance(item, Armor) else None,
            enchantments=[dto.EnchantmentResponse(**vars(e)) for e in item.enchantments],
        )

    def hero(self, hero: Hero) -> dto.HeroResponse:
        evasion, barrier = hero.hero_class.defense_stats(hero.level)
        return dto.HeroResponse(
            name=hero.name, hero_class_code=hero.hero_class.code,
            hero_class_name=hero.hero_class.display_name, level=hero.level,
            level_damage_bonus=(hero.level - 1) * DAMAGE_PER_LEVEL,
            evasion=evasion, barrier=barrier, health=hero.health,
            max_health=hero.max_health, experience=hero.experience,
            experience_to_next_level=hero.experience_to_next_level, gold=hero.gold,
            weapon=self.item(hero.weapon), armor=self.item(hero.armor),
            inventory=[dto.InventoryEntryResponse(inventory_index=i, item=self.item(item))
                       for i, item in enumerate(hero.inventory)],
            achievements=[dto.AchievementResponse(code=a.code, name=a.display_name,
                                                   description=a.description)
                          for a in hero.achievements],
        )

    def battle(self, battle: BattleReport) -> dto.BattleResponse:
        return dto.BattleResponse(
            hero=dto.ParticipantResponse(**vars(battle.hero)),
            enemy=dto.ParticipantResponse(**vars(battle.enemy)),
            outcome=battle.outcome.value,
            events=[dto.BattleEventResponse(
                round=e.round, type=e.type.value, source=e.source.value,
                target=e.target.value, amount=e.amount,
                target_health_after=e.target_health_after,
            ) for e in battle.events],
        )

    def expedition(self, report: ExpeditionReport) -> dto.ExpeditionResponse:
        return dto.ExpeditionResponse(
            seed=str(report.seed), location_code=report.location_code,
            tactic_code=report.tactic_code, battle=self.battle(report.battle),
            rewards=dto.RewardsResponse(
                experience=report.rewards.experience, gold=report.rewards.gold,
                loot=[self.item(report.rewards.loot)] if report.rewards.loot else [],
                levels_gained=report.rewards.levels_gained,
            ),
        )
