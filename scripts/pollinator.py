"""Render the public GitHub calendar with a moving bee and a short amber trail."""
import datetime as dt
from html.parser import HTMLParser
from math import ceil, hypot, pi, sin
from pathlib import Path
import urllib.request

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/users/Yash-Tripath1/contributions"
THEMES = {
    "dark": ("#0d1117", "#98a7b7", ["#212830", "#104632", "#16754a", "#26a867", "#58d68d"]),
    "light": ("#ffffff", "#576574", ["#e8edf1", "#ace5c6", "#54bd89", "#258557", "#105834"]),
}
GOLD = ["#000000", "#95612a", "#bf7e2e", "#e7a742", "#ffd37a"]


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.levels = {}

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "td" and "data-date" in data and "data-level" in data:
            day = dt.date.fromisoformat(data["data-date"])
            level = int(data["data-level"])
            if not 0 <= level <= 4 or day in self.levels:
                raise ValueError("Invalid or repeated calendar cell")
            self.levels[day] = level


def parse(html):
    calendar = Calendar()
    calendar.feed(html)
    dates = sorted(calendar.levels)
    if not 365 <= len(dates) <= 371 or dates[0].weekday() != 6:
        raise ValueError("Expected a full calendar starting on Sunday")
    if (dates[-1] - dates[0]).days != len(dates) - 1:
        raise ValueError("Missing dates in calendar")
    return [calendar.levels[day] for day in dates], dates[0]


def center(day):
    col, row = divmod(day, 7)
    return 56 + 18 * col, 44 + 18 * row


def route(levels):
    """Snake through consecutive weeks, stopping only at active cells."""
    for col in range(ceil(len(levels) / 7)):
        for row in (range(7) if col % 2 == 0 else reversed(range(7))):
            day = col * 7 + row
            if day < len(levels) and levels[day]:
                yield day


def tile(draw, day, color):
    x, y = center(day)
    draw.polygon([(x-7,y-4), (x,y-8), (x+7,y-4), (x+7,y+4), (x,y+8), (x-7,y+4)], color)


def board(levels, start, theme):
    bg, text, colors = THEMES[theme]
    image = Image.new("RGB", (1024, 180), bg)
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    for day, level in enumerate(levels):
        tile(draw, day, colors[level])
        date = start + dt.timedelta(days=day)
        if date.day == 1 and day < len(levels)-7:
            draw.text((center(day)[0]-6, 8), date.strftime("%b"), fill=text, font=font)
    for i, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        draw.text((37, center(i)[1]), label, anchor="rm", fill=text, font=font)
    return image


def sprite(up):
    """Supersample the wings and striped body on a transparent canvas."""
    img = Image.new("RGBA", (168, 144))
    d = ImageDraw.Draw(img)
    dark = "#6e4119"
    d.polygon([(6, 87), (42, 80), (40, 104)], fill=dark)
    d.ellipse((26, 61, 131, 125), "#ffc342", dark, 7)
    for x in (50, 80):
        d.arc((x-30, 57, x+23, 133), -66, 66, dark, 13)
    d.ellipse((110, 63, 153, 112), dark)
    d.ellipse((135, 74, 143, 82), "#fff4cd")
    d.line((129, 68, 139, 48, 151, 46), dark, 5)
    d.ellipse((146, 41, 156, 51), dark)
    d.ellipse((42, 6 if up else 40, 86, 78), "#fffdf4", dark, 5)
    d.ellipse((76, 14 if up else 44, 113, 78), "#fffdf4", dark, 5)
    return img.resize((36, 31), Image.Resampling.LANCZOS)


def frames(levels, start, theme):
    background = board(levels, start, theme)
    draw = ImageDraw.Draw(background)
    wings = [sprite(False), sprite(True)]
    previous = (40, 44)
    tick = 0
    trail = []
    colors = THEMES[theme][2]
    for day in route(levels):
        x, y = center(day)
        px, py = previous
        steps = max(3, ceil(hypot(x-px, y-py)/7))
        for step in range(1, steps+1):
            f = step / steps
            if step == steps:
                tile(draw, day, GOLD[levels[day]])
                trail.append(day)
                if len(trail) > 5:
                    old = trail.pop(0)
                    tile(draw, old, colors[levels[old]])
            frame = background.copy()
            bee = wings[(tick // 2) % 2]
            pos = (round(px+(x-px)*f)-18, round(py+(y-py)*f-3*sin(f*pi))-20)
            frame.paste(bee, pos, bee)
            yield frame
            tick += 1
        previous = (x, y)
    yield board(levels, start, theme)


def save(levels, start, theme, path):
    # Fix the palette across frames for smooth motion and small updates.
    palette = board(levels, start, theme)
    draw = ImageDraw.Draw(palette)
    for i, color in enumerate(THEMES[theme][2] + GOLD):
        draw.rectangle((i*25, 0, i*25+20, 20), color)
    bee = sprite(True)
    palette.paste(bee, (20, 110), bee)
    palette = palette.quantize(colors=96)
    images = (im.quantize(palette=palette, dither=Image.Dither.NONE)
              for im in frames(levels, start, theme))
    first = next(images)
    first.save(path, save_all=True, append_images=images, duration=40,
               loop=0, disposal=1, optimize=False, palette=palette.getpalette())


if __name__ == "__main__":
    with urllib.request.urlopen(URL, timeout=40) as response:
        levels, start = parse(response.read().decode("utf-8"))
    for theme in THEMES:
        save(levels, start, theme, ROOT / f"assets/calendar-{theme}.gif")
