class HeroNotFoundError(ValueError):
    """The requested hero is not stored."""


class HeroAlreadyExistsError(ValueError):
    """A hero with this name is already stored."""


class InsufficientGoldError(ValueError):
    """The hero cannot afford the purchase."""
