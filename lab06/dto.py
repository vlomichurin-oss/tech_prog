from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")


class CreateHeroRequest(ApiModel):
    name: str = Field(min_length=1, max_length=20)
    hero_class_code: str = Field(min_length=1)

    @field_validator("name")
    @classmethod
    def valid_name(cls, value: str) -> str:
        if not value.strip() or any(not (c.isalpha() or c.isdigit() or c in " _-") for c in value):
            raise ValueError("Имя: буквы, цифры, пробел, _ или -")
        return value


class PurchaseRequest(ApiModel):
    item_code: str = Field(min_length=1)


class InventoryRequest(ApiModel):
    inventory_index: int = Field(ge=0, strict=True)


class ExpeditionRequest(ApiModel):
    location_code: str = Field(min_length=1)
    tactic_code: str = Field(min_length=1)


class FieldError(ApiModel):
    field: str
    message: str


class ApiError(ApiModel):
    code: str
    message: str
    fields: list[FieldError]


class EnchantmentResponse(ApiModel):
    code: str
    name: str
    bonus_damage: int
    bonus_defense: float
    bonus_price: int


class ItemResponse(ApiModel):
    code: str
    name: str
    type: str
    description: str
    price: int
    sell_price: int
    damage: int | None
    min_damage: int | None
    max_damage: int | None
    critical_chance: float | None
    defense: float | None
    enchantments: list[EnchantmentResponse]


class InventoryEntryResponse(ApiModel):
    inventory_index: int
    item: ItemResponse


class AchievementResponse(ApiModel):
    code: str
    name: str
    description: str


class HeroResponse(ApiModel):
    name: str
    hero_class_code: str
    hero_class_name: str
    level: int
    level_damage_bonus: int
    evasion: float
    barrier: int
    health: int
    max_health: int
    experience: int
    experience_to_next_level: int
    gold: int
    weapon: ItemResponse
    armor: ItemResponse
    inventory: list[InventoryEntryResponse]
    achievements: list[AchievementResponse]


class HeroClassResponse(ApiModel):
    code: str
    name: str
    base_health: int
    evasion: float
    barrier: int
    starter_kit: list[ItemResponse]


class LocationResponse(ApiModel):
    code: str
    name: str
    recommended_level: int


class TacticResponse(ApiModel):
    code: str
    name: str
    description: str


class TradeResponse(ApiModel):
    item: ItemResponse
    gold_change: int
    hero: HeroResponse


class EquipmentChangeResponse(ApiModel):
    item: ItemResponse
    hero: HeroResponse


class ParticipantResponse(ApiModel):
    code: str
    name: str
    max_health: int


class BattleEventResponse(ApiModel):
    round: int
    type: str
    source: str
    target: str
    amount: int
    target_health_after: int


class BattleResponse(ApiModel):
    hero: ParticipantResponse
    enemy: ParticipantResponse
    outcome: str
    events: list[BattleEventResponse]


class RewardsResponse(ApiModel):
    experience: int
    gold: int
    loot: list[ItemResponse]
    levels_gained: int


class ExpeditionResponse(ApiModel):
    seed: str
    location_code: str
    tactic_code: str
    battle: BattleResponse
    rewards: RewardsResponse


class ExpeditionResultResponse(ApiModel):
    expedition: ExpeditionResponse
    hero: HeroResponse
