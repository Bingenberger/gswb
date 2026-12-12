"""Erzeugt die App-Symbole der Offline-Fassung (einmalig lokal, Ergebnis ist eingecheckt).

Motiv: „Aa“ in Fredoka Bold auf der Grundfarbe des Wörterbuchs, darunter ein Strich in Pfirsich.
Aufruf: python3 scripts/offline/pwa/make_icons.py   (braucht Pillow)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / "static/fonts/Fredoka-Bold.ttf"
INK = (36, 48, 66)          # --ink #243042
ACCENT = (255, 214, 186)    # Pfirsich, passend zu --apricot-milk
WHITE = (255, 255, 255)


def motiv(size: int, inhalt: float, rund: bool) -> Image.Image:
    """inhalt: Anteil der Kantenlänge, den das Motiv einnimmt (maskable: kleiner)."""
    big = size * 4
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0) if rund else INK + (255,))
    d = ImageDraw.Draw(img)
    if rund:
        d.rounded_rectangle((0, 0, big - 1, big - 1), radius=big * 0.22, fill=INK)
    font = ImageFont.truetype(str(FONT), int(big * 0.46 * inhalt))
    box = d.textbbox((0, 0), "Aa", font=font, anchor="ls")
    w = box[2] - box[0]
    x = (big - w) / 2 - box[0]
    y = big * (0.5 + 0.13 * inhalt)
    d.text((x, y), "Aa", font=font, fill=WHITE, anchor="ls")
    strich = big * 0.07 * inhalt
    oben = y + big * 0.06 * inhalt
    d.rounded_rectangle((big / 2 - w * 0.5, oben, big / 2 + w * 0.5, oben + strich), radius=strich / 2, fill=ACCENT)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    motiv(192, 1.0, True).save(HERE / "icon-192.png")
    motiv(512, 1.0, True).save(HERE / "icon-512.png")
    motiv(512, 0.72, False).save(HERE / "icon-maskable-512.png")
    motiv(180, 0.9, False).convert("RGB").save(HERE / "apple-touch-icon.png")


if __name__ == "__main__":
    main()
