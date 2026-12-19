from sqlalchemy import Engine, select
from sqlalchemy.orm import Session, joinedload, selectinload

from lab04.hero.hero import Hero
from lab04.item.item_catalog import ItemCatalog
from lab04.storage.hero_repository import HeroRepository
from .mapper import to_entity, to_hero
from .model import HeroEntity, HeroItemEntity


HERO_WITH_EQUIPMENT = select(HeroEntity).options(
    joinedload(HeroEntity.items).selectinload(HeroItemEntity.enchantments),
    selectinload(HeroEntity.achievements),
)


class SqlAlchemyHeroRepository(HeroRepository):
    def __init__(self, engine: Engine, catalog: ItemCatalog):
        self.engine = engine
        self.catalog = catalog

    def find_by_name(self, name: str) -> Hero | None:
        query = HERO_WITH_EQUIPMENT.where(HeroEntity.name == name)
        with Session(self.engine) as session:
            entity = session.scalars(query).unique().one_or_none()
            return to_hero(entity, self.catalog) if entity else None

    def find_all(self) -> list[Hero]:
        query = HERO_WITH_EQUIPMENT.order_by(HeroEntity.id)
        with Session(self.engine) as session:
            return [to_hero(entity, self.catalog) for entity in session.scalars(query).unique()]

    def save(self, hero: Hero) -> None:
        query = HERO_WITH_EQUIPMENT.where(HeroEntity.name == hero.name)
        with Session(self.engine) as session, session.begin():
            entity = session.scalars(query).unique().one_or_none()
            session.add(to_entity(hero, entity or HeroEntity()))

