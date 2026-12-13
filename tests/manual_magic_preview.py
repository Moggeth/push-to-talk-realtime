"""Render the real reveal from synthetic pixels only. No desktop or clipboard access."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))


def main():
    from magic_reveal import Reveal, analyze

    bg = (33, 34, 38)
    font = ImageFont.truetype("segoeui.ttf", 26)
    text = "Just a little bit of magic."
    box = Image.new("RGB", (round(font.getlength(text)) + 4, 36), bg)
    ImageDraw.Draw(box).text((1, 0), text, font=font, fill=(245, 245, 247))
    size = (box.width + 72, 104)
    effect = Reveal(size, [analyze(box, 36, 34)])
    canvas = Image.new("RGBA", size, bg)
    canvas.paste(box, (36, 34))
    frames = [Image.alpha_composite(canvas, effect.frame(i / 50)).convert("RGB") for i in range(51)]
    output = root / "output"
    output.mkdir(exist_ok=True)
    frames[0].save(
        output / "magic-preview.gif",
        save_all=True,
        append_images=frames[1:],
        duration=[280] + [20] * 49 + [1000],
        loop=0,
    )
    frames[21].save(output / "magic-frame.png")


if __name__ == "__main__":
    main()
