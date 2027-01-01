"""Image asset resolution and PhotoImage caching for the Tkinter GUI."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from pyschieber.suit import Suit

if TYPE_CHECKING:
    from pyschieber.card import Card
    from pyschieber.trumpf import Trumpf

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

_SUIT_FILENAMES: dict[Suit, str] = {
    Suit.ROSE: "rosen",
    Suit.BELL: "schellen",
    Suit.SHIELD: "schilten",
    Suit.ACORN: "eichel",
}

_VALUE_FILENAMES: dict[int, str] = {
    6: "sechs",
    7: "sieben",
    8: "acht",
    9: "neun",
    10: "banner",
    11: "under",
    12: "ober",
    13: "koenig",
    14: "ass",
}


def ensure_gui_dependencies() -> None:
    """Verify optional GUI dependencies are installed."""
    try:
        import PIL.Image
        import PIL.ImageEnhance
        import PIL.ImageTk  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            "GUI mode requires Pillow. Install optional GUI dependencies with:\n"
            '  pip install -e ".[gui]"'
        ) from exc


def card_asset_name(card: Card | None, *, empty: bool = False) -> str:
    """Return the card image stem for a card, card back, or empty slot."""
    if empty:
        return "leer"
    if card is None:
        return "deckblatt"
    suit_name = _SUIT_FILENAMES[card.suit]
    value_name = _VALUE_FILENAMES[card.value]
    return f"{suit_name}-{value_name}"


class AssetCache:
    """Lazy loader and cache for Tkinter PhotoImage assets."""

    def __init__(self, assets_dir: Path = ASSETS_DIR) -> None:
        ensure_gui_dependencies()
        from PIL import Image, ImageEnhance, ImageTk

        self._image_mod = Image
        self._enhance_mod = ImageEnhance
        self._imagetk_mod = ImageTk
        self.assets_dir = assets_dir
        self._cache: dict[tuple[str, int, float, bool], Any] = {}

    def load_image(
        self,
        relative_path: str,
        *,
        rotation: int = 0,
        scale: float = 1.0,
        dimmed: bool = False,
        size: tuple[int, int] | None = None,
    ) -> Any:
        """Load, transform, and cache a PhotoImage."""
        key = (f"{relative_path}:{size}", rotation, round(scale, 3), dimmed)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        path = self.assets_dir / relative_path
        with self._image_mod.open(path) as raw:
            image = raw.convert("RGBA")
        if size is not None:
            image = image.resize(size)
        elif scale != 1.0:
            width, height = image.size
            image = image.resize(
                (max(1, int(width * scale)), max(1, int(height * scale)))
            )
        if rotation:
            image = image.rotate(angle=rotation, expand=True)
        if dimmed:
            image = self._enhance_mod.Brightness(image).enhance(0.45)

        photo = self._imagetk_mod.PhotoImage(image)
        self._cache[key] = photo
        return photo

    def card_image(
        self,
        card: Card | None,
        *,
        rotation: int = 0,
        scale: float = 0.48,
        dimmed: bool = False,
        empty: bool = False,
    ) -> Any:
        """Return a cached PhotoImage for a card, back, or empty slot."""
        stem = card_asset_name(card, empty=empty)
        return self.load_image(
            f"cards/{stem}.gif",
            rotation=rotation,
            scale=scale,
            dimmed=dimmed,
        )

    def trumpf_image(
        self,
        trumpf: Trumpf,
        *,
        size: tuple[int, int] = (72, 72),
        dimmed: bool = False,
    ) -> Any:
        """Return a cached PhotoImage for a trumpf icon (including SCHIEBEN)."""
        filename = (
            "geschoben.jpg" if trumpf.name == "SCHIEBEN" else f"{trumpf.name}.jpg"
        )
        return self.load_image(filename, size=size, dimmed=dimmed)

    def geschoben_image(self, *, size: tuple[int, int] = (72, 72)) -> Any:
        """Return a cached PhotoImage for the geschoben badge."""
        return self.load_image("geschoben.jpg", size=size)

    def background_image(
        self, name: str, *, size: tuple[int, int] | None = None
    ) -> Any:
        """Return a cached PhotoImage for table/background textures."""
        return self.load_image(name, size=size)
