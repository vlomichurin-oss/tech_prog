"""REST endpoints: transport/validation here, game rules in GameFacade."""

from __future__ import annotations

import logging
from pathlib import Path
from threading import RLock
from urllib.parse import quote

from fastapi import FastAPI, Path as ApiPath, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from lab04.core.game_errors import HeroAlreadyExistsError, HeroNotFoundError, InsufficientGoldError
from lab04.core.unknown_code_error import UnknownCodeError
from lab04.game.game_facade import GameFacade

from . import dto
from .mapper import GameMapper

logger = logging.getLogger(__name__)
DEFAULT_SAVE = Path(__file__).resolve().parent / "saves" / "heroes.json"


class InvalidInventoryIndex(ValueError):
    pass


def create_app(save_file: Path = DEFAULT_SAVE) -> FastAPI:
    app = FastAPI(title="Игра: лабораторная работа 6", version="1.0", docs_url="/docs", openapi_url="/openapi")
    # The optional prepared browser client runs on port 3000 and calls this API on 8080.
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    game = GameFacade(save_file)
    mapper = GameMapper(game)
    lock = RLock()  # A single game instance and its file-backed repository are shared by all requests.
    api = "/api/v1"

    def error(status: int, code: str, message: str, fields: list[dict] | None = None):
        return JSONResponse(status_code=status, content=dto.ApiError(
            code=code, message=message, fields=fields or [],
        ).model_dump(by_alias=True))

    @app.exception_handler(HeroNotFoundError)
    async def hero_missing(_, exc):
        return error(404, "HERO_NOT_FOUND", str(exc))

    @app.exception_handler(HeroAlreadyExistsError)
    async def hero_exists(_, exc):
        return error(409, "HERO_NAME_TAKEN", str(exc))

    @app.exception_handler(InsufficientGoldError)
    async def no_gold(_, exc):
        return error(409, "INSUFFICIENT_GOLD", str(exc))

    @app.exception_handler(UnknownCodeError)
    async def unknown_code(_, exc):
        return error(400, "UNKNOWN_CODE", str(exc))

    @app.exception_handler(InvalidInventoryIndex)
    async def invalid_index(_, exc):
        return error(400, "INVALID_INVENTORY_INDEX", str(exc))

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_, exc):
        fields = [{"field": ".".join(str(p) for p in entry["loc"] if p != "body"),
                   "message": entry["msg"]} for entry in exc.errors()]
        return error(400, "VALIDATION_ERROR", "Проверьте поля запроса", fields)

    @app.exception_handler(HTTPException)
    async def http_error(_, exc):
        return error(exc.status_code, "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR", str(exc.detail))

    @app.exception_handler(Exception)
    async def unexpected(request, exc):
        logger.exception("Ошибка %s %s: %s", request.method, request.url.path, type(exc).__name__)
        return error(500, "INTERNAL_ERROR", "Не удалось выполнить запрос")

    def inventory_item(hero_name: str, index: int):
        hero = game.hero(hero_name)
        if index >= len(hero.inventory):
            raise InvalidInventoryIndex(f"В инвентаре нет предмета с индексом {index}")
        return hero.inventory[index]

    @app.get(f"{api}/hero-classes", response_model=list[dto.HeroClassResponse], tags=["Игровой каталог"])
    def hero_classes():
        with lock:
            return [dto.HeroClassResponse(
                code=c.code, name=c.display_name, base_health=c.base_health,
                evasion=c.evasion, barrier=c.barrier,
                starter_kit=[mapper.item(i) for i in game.starter_kit(c.code)],
            ) for c in game.hero_classes]

    @app.get(f"{api}/locations", response_model=list[dto.LocationResponse], tags=["Игровой каталог"])
    def locations():
        with lock:
            return [dto.LocationResponse(code=x.code, name=x.display_name,
                                         recommended_level=x.recommended_level) for x in game.locations]

    @app.get(f"{api}/tactics", response_model=list[dto.TacticResponse], tags=["Игровой каталог"])
    def tactics():
        with lock:
            return [dto.TacticResponse(code=x.code, name=x.display_name,
                                       description=x.description) for x in game.tactics]

    @app.get(f"{api}/shop/items", response_model=list[dto.ItemResponse], tags=["Игровой каталог"])
    def shop_items():
        with lock:
            return [mapper.item(x) for x in game.showcase]

    @app.get(f"{api}/heroes", response_model=list[dto.HeroResponse], tags=["Герои"])
    def heroes():
        with lock:
            return [mapper.hero(x) for x in game.heroes]

    @app.post(f"{api}/heroes", response_model=dto.HeroResponse, status_code=201, tags=["Герои"])
    def create_hero(body: dto.CreateHeroRequest, response: Response):
        with lock:
            hero = game.create_hero(body.name, body.hero_class_code)
            response.headers["Location"] = f"{api}/heroes/{quote(hero.name, safe='')}"
            return mapper.hero(hero)

    @app.get(f"{api}/heroes/{{heroName}}", response_model=dto.HeroResponse, tags=["Герои"])
    def get_hero(hero_name: str = ApiPath(alias="heroName")):
        with lock:
            return mapper.hero(game.hero(hero_name))

    @app.post(f"{api}/heroes/{{heroName}}/purchases", response_model=dto.TradeResponse, tags=["Игра"])
    def purchase(body: dto.PurchaseRequest, hero_name: str = ApiPath(alias="heroName")):
        with lock:
            item = game.buy(hero_name, body.item_code)
            return dto.TradeResponse(item=mapper.item(item), gold_change=-item.price,
                                     hero=mapper.hero(game.hero(hero_name)))

    @app.post(f"{api}/heroes/{{heroName}}/sales", response_model=dto.TradeResponse, tags=["Игра"])
    def sale(body: dto.InventoryRequest, hero_name: str = ApiPath(alias="heroName")):
        with lock:
            item = inventory_item(hero_name, body.inventory_index)
            price = game.sell(hero_name, body.inventory_index)
            return dto.TradeResponse(item=mapper.item(item), gold_change=price,
                                     hero=mapper.hero(game.hero(hero_name)))

    @app.post(f"{api}/heroes/{{heroName}}/equipment-changes", response_model=dto.EquipmentChangeResponse, tags=["Игра"])
    def change_equipment(body: dto.InventoryRequest, hero_name: str = ApiPath(alias="heroName")):
        with lock:
            inventory_item(hero_name, body.inventory_index)
            item = game.equip(hero_name, body.inventory_index)
            return dto.EquipmentChangeResponse(item=mapper.item(item),
                                                hero=mapper.hero(game.hero(hero_name)))

    @app.post(f"{api}/heroes/{{heroName}}/expeditions", response_model=dto.ExpeditionResultResponse, tags=["Игра"])
    def expedition(body: dto.ExpeditionRequest, hero_name: str = ApiPath(alias="heroName")):
        with lock:
            report = game.explore(hero_name, body.location_code, body.tactic_code)
            return dto.ExpeditionResultResponse(expedition=mapper.expedition(report),
                                                hero=mapper.hero(game.hero(hero_name)))

    @app.get(f"{api}/heroes/{{heroName}}/expeditions", response_model=list[dto.ExpeditionResponse], tags=["Игра"])
    def expeditions(hero_name: str = ApiPath(alias="heroName")):
        with lock:
            game.hero(hero_name)
            return [mapper.expedition(x) for x in game.journal(hero_name)]

    return app


app = create_app()
