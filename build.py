import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlparse

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
ADDRESS = json.loads((HERE / "site.json").read_text(encoding="utf-8"))["address"].rstrip("/")
TEXT = json.loads((SRC / "text.json").read_text(encoding="utf-8"))
PAGES = {"home": "/", "about": "/about", "check": "/check"}
IN_SEARCH = ["home", "about"]
TAG = re.compile(r"""<([a-zA-Z][\w-]*)((?:\s+[^\s=>"'/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'>]+))?)*)\s*(/?)>""")
ATTR = re.compile(r"""([^\s=>"'/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?""")
CODE = re.compile(r"<(script|style)\b.*?</\1>", re.S)
esc = lambda s: html.escape(str(s), quote=True)
digits = str.maketrans("0123456789,", "٠١٢٣٤٥٦٧٨٩٬")


def ar_path(path):
    return "/ar" + (path[1:] if path[1:2] in ("", "#", "?") else path)


def mark(tag, pair, extra=""):
    return f'<{tag}{extra} data-ar="{esc(pair[1])}">{esc(pair[0])}</{tag}>'


def whatsapp(name, course=("", ""), price=("", "")):
    links = []
    for i, text in enumerate(TEXT["messages"][name]):
        text = text.replace("{course}", course[i]).replace("{price}", price[i])
        links.append(esc(f"https://wa.me/{TEXT['whatsapp']}?text={quote(text, safe="!'()*")}"))
    return f'href="{links[0]}" data-ar-href="{links[1]}"'


def price_of(course):
    if not course["price"]:
        return TEXT["labels"]["unpriced"]
    number = f"{course['price']:,}"
    en, ar = TEXT["labels"]["price"]
    return en.replace("{n}", number), ar.replace("{n}", number.translate(digits))


def bars(level):
    if not level:
        return ""
    rects = ""
    for i in range(1, 5):
        kind = ' class="in1"' if i < level else ' class="now"' if i == level else ""
        rects += f'<rect x="{(i - 1) * 7}" y="{22 - i * 5.5:g}" width="5" height="{i * 5.5:g}" rx="2"{kind}/>'
    return f'<svg class="lvl" viewBox="0 0 27 22" aria-hidden="true">{rects}</svg>'


def course_block(course, icon):
    name, price = course["name"], price_of(course)
    joined = [re.sub(r" (\d)$", "\u00a0\\1", x) for x in name]
    topics = "".join(mark("li", x) for x in course["topics"])
    ask = whatsapp("join", name, price) if course["price"] else whatsapp("ask", name)
    ask_class = "" if course["price"] else ' class="ask"'
    link = lambda kind, target, label: f'<a class="btn {kind}" target="_blank" rel="noopener" {target}>{icon}{mark("span", label)}</a>'
    return (
        f'<details id="course-{course["code"]}"><summary><b>{bars(course.get("level"))}{mark("span", joined)}</b>{mark("span", course["who"])}'
        f'{mark("strong", price, ask_class)}<i></i></summary>'
        f'<div class="body"><div class="more"><ul>{topics}</ul><div class="go">'
        f'{link("deep", ask, TEXT["labels"]["mine"])}{link("line", whatsapp("firm", name), TEXT["labels"]["firm"])}</div></div></div></details>'
    )


def courses(icon):
    groups = []
    for group in TEXT["groups"]:
        note = mark("p", group["note"]) if group["note"] else ""
        blocks = "\n".join(course_block(x, icon) for x in group["courses"])
        groups.append(f'<div class="group">{mark("h3", group["title"])}{note}<div>\n{blocks}\n</div></div>')
    return "\n".join(groups)


def tracks():
    blocks = []
    for track in TEXT["tracks"]:
        n = len(track["topics"])
        count = (f"{n} topics", f"{str(n).translate(digits)} {'موضوع' if n > 10 else 'مواضيع'}")
        items = "".join("<li>" + mark("a", x, f' target="_blank" rel="noopener" {whatsapp("ask", x)}') + "</li>" for x in track["topics"])
        blocks.append(f'<details><summary>{mark("b", track["title"])}{mark("span", count)}<i></i></summary><div class="body"><ul>{items}</ul></div></details>')
    return "\n".join(blocks)


def qr():
    path = SRC / "qr.svg"
    svg = path.read_text(encoding="utf-8").strip()
    if f'data-address="{ADDRESS}"' not in svg:
        try:
            import segno
        except ImportError:
            sys.exit("The address changed, so the QR code needs a new drawing. Run: py -m pip install segno, then py build.py again.")
        drawn = segno.make(ADDRESS, error="m").svg_inline(border=2, dark="#05161a", omitsize=True)
        shape = re.search(r'viewBox="[^"]+"', drawn).group(), re.search(r"<path.*?/>", drawn).group()
        opening = re.sub(r'data-address="[^"]*"', f'data-address="{ADDRESS}"', re.match(r"<svg[^>]*>", svg).group())
        svg = re.sub(r'viewBox="[^"]+"', shape[0], opening) + shape[1] + "</svg>"
        path.write_text(svg + "\n", encoding="utf-8")
    return re.sub(r' data-address="[^"]*"', "", svg)


def address_tags(path):
    en, ar = ADDRESS + path, ADDRESS + ar_path(path)
    return (
        f'<link rel="canonical" href="{en}" data-ar-href="{ar}">\n<link rel="alternate" hreflang="en" href="{en}">\n'
        f'<link rel="alternate" hreflang="ar" href="{ar}">\n<link rel="alternate" hreflang="x-default" href="{en}">'
    )


def share_tags(path):
    return (
        f'<meta property="og:url" content="{ADDRESS}{path}" data-ar-content="{ADDRESS}{ar_path(path)}">\n'
        f'<meta property="og:locale" content="en_US" data-ar-content="ar_EG">\n<meta property="og:image" content="{ADDRESS}/share.jpg">\n'
        '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">'
    )


def fill(name):
    page = (SRC / f"{name}.html").read_text(encoding="utf-8")
    path = PAGES[name]
    icon = re.search(r'<svg viewBox="0 0 24 24".*?</svg>', page, re.S)
    parts = {
        "footer": lambda: (SRC / "footer.html").read_text(encoding="utf-8").strip(),
        "courses": lambda: courses(icon.group()),
        "tracks": tracks,
        "qr": qr,
        "host": lambda: urlparse(ADDRESS).netloc,
        "address": lambda: address_tags(path),
        "share": lambda: share_tags(path),
        "switch": lambda: f'<a class="lang" id="lang" href="{ar_path(path)}" data-ar-href="{path}" hreflang="ar" data-ar-hreflang="en" lang="ar" data-ar-lang="en" data-ar="English">العربية</a>',
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m.group(1)](), page)


def translate_tag(tag, arabic):
    name, attrs, closing = tag.groups()
    pairs = [[m.group(1), next((x for x in m.groups()[1:] if x is not None), None)] for m in ATTR.finditer(attrs)]
    have = dict(pairs)
    if name == "html":
        return f'<html lang="{"ar" if arabic else "en"}" dir="{"rtl" if arabic else "ltr"}">'
    if name == "a" and "data-ar-href" not in have and re.split(r"[#?]", have.get("href") or "")[0] in PAGES.values():
        pairs.append(["data-ar-href", ar_path(have["href"])])
        have = dict(pairs)
    if "data-wa" in have or "data-topic" in have:
        raise SystemExit(f"Unresolved WhatsApp link in {name}")
    other = {k.removeprefix("data-ar-"): v for k, v in pairs if k.startswith("data-ar-")}
    result = []
    for key, value in pairs:
        if key.startswith("data-ar-"):
            attr = key.removeprefix("data-ar-")
            key, value = f"data-other-{attr}", have[attr] if arabic else value
        elif arabic and key in other:
            value = other[key]
        result.append(key if value is None else f'{key}="{value}"')
    return f"<{name}{''.join(' ' + x for x in result)}{closing}>"


def resolve_whatsapp(page):
    page = re.sub(r'data-wa="(\w+)"', lambda m: whatsapp(m.group(1)), page)

    def topic(m):
        return m.group().replace("data-topic", whatsapp("firm", (html.unescape(m.group(2)), html.unescape(m.group(1)))))

    return re.sub(r'<a data-topic [^>]*data-ar="([^"]*)">([^<]*)</a>', topic, page)


def translate(page, arabic):
    out, at = [], 0
    code = [m.span() for m in CODE.finditer(page)]
    for tag in TAG.finditer(page):
        if tag.start() < at or any(a < tag.start() < b for a, b in code):
            continue
        out.append(page[at:tag.start()])
        at = tag.end()
        opening = translate_tag(tag, arabic)
        text = re.search(r'\sdata-ar="([^"]*)"', tag.group())
        if text:
            end = page.index("<", at)
            if not page.startswith(f"</{tag.group(1)}>", end):
                raise SystemExit(f"This text holds another tag, so it can't be translated: {tag.group()[:120]}")
            english, arabic_text = html.unescape(page[at:end]), html.unescape(text.group(1))
            here, other = (arabic_text, english) if arabic else (english, arabic_text)
            opening = opening.replace(text.group().strip(), f'data-other="{esc(other)}"')
            out += [opening, html.escape(here, quote=False)]
            at = end
        else:
            out.append(opening)
    return "".join(out) + page[at:]


def build():
    (HERE / "ar").mkdir(exist_ok=True)
    files = {"home": ("index.html", "ar.html"), "about": ("about.html", "ar/about.html"), "check": ("check.html", "ar/check.html")}
    for name, targets in files.items():
        page = resolve_whatsapp(fill(name))
        for arabic, target in enumerate(targets):
            (HERE / target).write_text(translate(page, bool(arabic)), encoding="utf-8", newline="\n")
    urls = [ADDRESS + x for name in IN_SEARCH for x in (PAGES[name], ar_path(PAGES[name]))]
    rows = "".join(f"  <url><loc>{x}</loc></url>\n" for x in urls)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n'
    (HERE / "sitemap.xml").write_text(sitemap, encoding="utf-8", newline="\n")
    (HERE / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {ADDRESS}/sitemap.xml\n", encoding="utf-8", newline="\n")
    print("Built for", ADDRESS)


build()
