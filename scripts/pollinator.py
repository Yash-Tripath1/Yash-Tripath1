"""Draw a rolling 37-week calendar of public commits authored by the profile owner."""
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from math import ceil, cos, hypot, pi, sin
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
USER = "Yash-Tripath1"


def fetch(start, end):
    """Reject partial snapshots and deduplicate commits mirrored across repos."""
    query = f"author:{USER} is:public author-date:{start}..{end}"
    headers = {"Accept": "application/vnd.github+json"}
    if os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    commits = {}
    for page in range(1, 11):
        params = urllib.parse.urlencode(dict(q=query, per_page=100, page=page, sort="author-date", order="asc"))
        req = urllib.request.Request("https://api.github.com/search/commits?" + params, headers=headers)
        with urllib.request.urlopen(req, timeout=35) as response:
            data = json.load(response)
        total = data["total_count"]
        if data["incomplete_results"] or total > 1000:
            raise ValueError("Incomplete commit search")
        for item in data["items"]:
            if (item["author"] or {}).get("login", "").lower() != USER.lower():
                raise ValueError("Unexpected commit author")
            stamp = dt.datetime.fromisoformat(item["commit"]["author"]["date"].replace("Z", "+00:00"))
            commits[item["sha"]] = stamp.astimezone(dt.timezone.utc).date()
        if page * 100 >= total:
            break
    if not commits or len(commits) != total:
        raise ValueError("Commit search changed during pagination")
    return Counter((day-start).days for day in commits.values() if start <= day <= end)


PAPER = "#f7f3e7"
INK = "#173e32"
GREEN = ["#e6e4d5", "#bccfb1", "#81aa88", "#467961", INK]
GOLD = ["#e6e4d5", "#f7d48c", "#edb347", "#d78831", "#ad5227"]


def center(day):
    col, row = divmod(day, 7)
    return (42 + 25 * col + 12 * (row % 2), 86 + 22 * row)


def route(days):
    """Weave down and up successive weeks, touching each active day once."""
    for col in range(37):
        for row in (range(7) if col % 2 == 0 else reversed(range(7))):
            day = 7 * col + row
            if days.get(day):
                yield day


def tile(draw, day, color):
    x, y = center(day)
    draw.polygon([(x + 12*cos(i*pi/3+pi/6), y + 12*sin(i*pi/3+pi/6))
                  for i in range(6)], fill=color)


def board(days, start):
    image = Image.new("RGB", (1000, 272), PAPER)
    draw = ImageDraw.Draw(image)
    small = ImageFont.load_default(size=15)
    draw.text((33, 14), "The pollinator", font=ImageFont.load_default(size=28), fill=INK)
    end = start + dt.timedelta(days=258)
    draw.text((968, 25), f"{start:%d %b %Y}  -  {end:%d %b %Y} UTC",
              fill="#a84c2c", anchor="ra", font=small)
    draw.line((33, 55, 966, 55), fill="#c9c6b9")
    for day in range(259):
        tile(draw, day, GREEN[min(4, days.get(day, 0))])
        date = start + dt.timedelta(days=day)
        if date.day == 1 and day < 254:
            draw.text((center(day)[0]-11, 237), date.strftime("%b"), fill=INK, font=small)
    return image


def sprite(up):
    """Supersample the wings and striped body on a transparent canvas."""
    img = Image.new("RGBA", (168, 144))
    d = ImageDraw.Draw(img)
    dark = "#30261b"
    d.polygon([(6, 87), (42, 80), (40, 104)], fill=dark)
    d.ellipse((26, 61, 131, 125), "#ffc342", dark, 7)
    for x in (50, 80):
        d.arc((x-30, 57, x+23, 133), -66, 66, dark, 13)
    d.ellipse((110, 63, 153, 112), dark)
    d.ellipse((135, 74, 143, 82), PAPER)
    d.line((129, 68, 139, 48, 151, 46), dark, 5)
    d.ellipse((146, 41, 156, 51), dark)
    d.ellipse((42, 6 if up else 40, 86, 78), "#fffdf4", dark, 5)
    d.ellipse((76, 14 if up else 44, 113, 78), "#fffdf4", dark, 5)
    return img.resize((42, 36), Image.Resampling.LANCZOS)


def frames(days, start):
    background = board(days, start)
    draw = ImageDraw.Draw(background)
    wings = [sprite(False), sprite(True)]
    previous = (15, 86)
    tick = 0
    for day in route(days):
        x, y = center(day)
        px, py = previous
        steps = max(4, ceil(hypot(x-px, y-py)/7))
        for step in range(1, steps+1):
            f = step / steps
            if step == steps:
                tile(draw, day, GOLD[min(days[day], 4)])
            frame = background.copy()
            bee = wings[(tick // 2) % 2]
            pos = (round(px+(x-px)*f)-21, round(py+(y-py)*f-5*sin(f*pi))-23)
            frame.paste(bee, pos, bee)
            yield frame
            tick += 1
        previous = (x, y)
    yield background


def save(days, start, path):
    # Use a single palette so pixels outside the moving bee stay constant.
    palette = board(days, start)
    draw = ImageDraw.Draw(palette)
    for i, color in enumerate(GREEN + GOLD):
        draw.rectangle((i*25, 0, i*25+20, 20), color)
    bee = sprite(True)
    palette.paste(bee, (20, 110), bee)
    palette = palette.quantize(colors=96)
    images = (im.quantize(palette=palette, dither=Image.Dither.NONE)
              for im in frames(days, start))
    first = next(images)
    first.save(path, save_all=True, append_images=images, duration=40,
               loop=0, disposal=1, optimize=False)


if __name__ == "__main__":
    today = dt.datetime.now(dt.timezone.utc).date()
    first = today - dt.timedelta(days=258)
    save(fetch(first, today), first, ROOT / "assets/pollinator.gif")
