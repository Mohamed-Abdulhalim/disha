import html
import json
import re
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, urlparse

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
PREVIEW = sys.argv[1:] == ["preview"]
ADDRESS = json.loads((HERE / "site.json").read_text(encoding="utf-8"))["address"].rstrip("/")
TEXT = json.loads((SRC / "text.json").read_text(encoding="utf-8"))
PAGES = {"home": "/", "about": "/about", "check": "/check"}
IN_SEARCH = ["home", "about"]
ARTICLES = "/articles"
LANGUAGES = ["en", "ar"]
NAME = ["Mostafa Mahmoud", "مصطفى محمود"]
MONTHS = "January February March April May June July August September October November December".split()
AR_MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
TAG = re.compile(r"""<([a-zA-Z][\w-]*)((?:\s+[^\s=>"'/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'>]+))?)*)\s*(/?)>""")
ATTR = re.compile(r"""([^\s=>"'/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?""")
CODE = re.compile(r"<(script|style)\b.*?</\1>", re.S)
esc = lambda s: html.escape(str(s), quote=True)
digits = str.maketrans("0123456789,", "٠١٢٣٤٥٦٧٨٩٬")


def fields(lines, needed, name):
    found = dict(re.split(r":\s*", x, maxsplit=1) for x in lines.splitlines() if x.strip())
    missing = [x for x in needed if not found.get(x)]
    if missing:
        sys.exit(f"{name} needs: {', '.join(missing)}")
    return found


def read_article(path):
    head, *parts = re.split(r"^--- (en|ar) ---\n", path.read_text(encoding="utf-8"), flags=re.M)
    article = fields(head, ("published", "draft", "course_link"), path.name)
    if article["draft"] not in ("yes", "no"):
        sys.exit(f"{path.name} needs draft: yes or draft: no")
    article |= {"path": f"{ARTICLES}/{path.stem}", "date": article.get("updated", article["published"])}
    for language, text in zip(parts[::2], parts[1::2]):
        top, body = text.strip().split("\n\n", 1)
        article[language] = fields(top, ("title", "description", "course", "course_text"), f"{path.name} ({language})") | {"body": body}
    if not parts:
        sys.exit(f"{path.name} needs a part that starts with --- en --- or --- ar ---")
    return article


def load_articles():
    found = [read_article(x) for x in sorted((SRC / "articles").glob("*.md"))]
    shown = [x for x in found if PREVIEW or x["draft"] == "no"]
    shown.sort(key=lambda x: int(x.get("order", 99)))
    return sorted(shown, key=lambda x: x["published"], reverse=True)


SHOWN = load_articles()


def ar_path(path):
    return "/ar" + (path[1:] if path[1:2] in ("", "#", "?") else path)


def address(path, arabic):
    return ar_path(path) if arabic else path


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


def inline(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(text, quote=False))

    def link(m):
        out = ' target="_blank" rel="noopener"' if m.group(2).startswith("http") else ""
        return f'<a href="{esc(html.unescape(m.group(2)))}"{out}>{m.group(1)}</a>'

    return re.sub(r"\[([^\]]+)\]\((\S+?)\)", link, text)


def article_body(text, arabic):
    blocks = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [x.strip() for x in block.splitlines()]
        if lines[0].startswith("[story]"):
            if PREVIEW:
                blocks.append(f'<p class="story">{TEXT["articles"]["story"][arabic]} {inline(lines[0][7:].strip())}</p>')
        elif lines[0].startswith("## "):
            blocks.append(f"<h2>{inline(lines[0][3:])}</h2>")
        elif all(x.startswith("- ") for x in lines):
            blocks.append("<ul>" + "".join(f"<li>{inline(x[2:])}</li>" for x in lines) + "</ul>")
        elif all(re.match(r"\d+\. ", x) for x in lines):
            blocks.append("<ol>" + "".join(f"<li>{inline(x.split('. ', 1)[1])}</li>" for x in lines) + "</ol>")
        else:
            blocks.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(blocks)


def day(value, arabic):
    year, month, number = value.split("-")
    shown = f"{int(number)} {(AR_MONTHS if arabic else MONTHS)[int(month) - 1]} {year}"
    return f'<time datetime="{value}">{shown.translate(digits) if arabic else shown}</time>'


def written(arabic):
    return [x for x in SHOWN if LANGUAGES[arabic] in x]


def article_list(articles, tag, arabic):
    rows = []
    for article in articles:
        text = article[LANGUAGES[arabic]]
        rows.append(
            f'<li><{tag}><a href="{address(article["path"], arabic)}">{esc(text["title"])}</a></{tag}>'
            f'<p>{esc(text["description"])}</p><small>{day(article["published"], arabic)}</small></li>'
        )
    return "\n".join(rows)


def article_page(template, text, path, kind, arabic, paired, data="", **parts):
    footer = (SRC / "footer.html").read_text(encoding="utf-8").strip()
    parts = {
        "title": esc(text["title"]), "description": esc(text["description"]), "url": ADDRESS + address(path, arabic), "site": ADDRESS,
        "name": NAME[arabic], "kind": kind, "data": data, "style": (SRC / "article-style.html").read_text(encoding="utf-8").strip(),
        "languages": "\n" + language_tags(path) if paired else "", "current": "page" if path == ARTICLES else "true",
        "switch": address(path if paired else ARTICLES if written(1 - arabic) else "/", 1 - arabic), "articles_footer": articles_footer(), **parts,
    }
    page = (SRC / template).read_text(encoding="utf-8")
    for name in ("head", "header"):
        page = page.replace("{{" + name + "}}", (SRC / f"article-{name}.html").read_text(encoding="utf-8").strip())
    page = page.replace("{{footer}}", footer).replace('href="{{switch}}"', f'href="{parts["switch"]}" data-ar-href="{parts["switch"]}"')
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m.group(1)], page)
    return re.sub(r'\sdata-other(-[\w-]+)?="[^"]*"', "", translate(page, arabic))


def article_data(article, arabic):
    zone, text = "T09:00:00+02:00", article[LANGUAGES[arabic]]
    data = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": text["title"], "description": text["description"],
        "inLanguage": LANGUAGES[arabic], "mainEntityOfPage": ADDRESS + address(article["path"], arabic),
        "datePublished": article["published"] + zone, "dateModified": article["date"] + zone,
        "author": {"@type": "Person", "name": NAME[arabic], "url": ADDRESS + address("/about", arabic)},
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def write_article(article, arabic):
    text, words = article[LANGUAGES[arabic]], TEXT["articles"]
    others = [x for x in written(arabic) if x is not article][:3]
    more = f'<section class="band more"><div class="in"><h2>{words["more"][arabic]}</h2><ul class="list">\n{article_list(others, "h3", arabic)}\n</ul></div></section>' if others else ""
    dates = f'<span>{day(article["published"], arabic)}</span>'
    if article.get("updated"):
        dates += f'<span>{words["updated"][arabic]} {day(article["updated"], arabic)}</span>'
    return article_page(
        "article.html", text, article["path"], "article", arabic, "en" in article and "ar" in article, article_data(article, arabic), dates=dates,
        body=article_body(text["body"], arabic), course=esc(text["course"]), course_text=esc(text["course_text"]),
        course_link=esc(article["course_link"]), ask=whatsapp("article", (text["title"], text["title"])), more=more,
    )


def write_list(arabic):
    text = {x: TEXT["articles"][x][arabic] for x in ("title", "description")}
    return article_page("articles.html", text, ARTICLES, "website", arabic, bool(written(1 - arabic)), list=article_list(written(arabic), "h2", arabic))


def list_link(attrs, label):
    here = [address(ARTICLES, arabic) for arabic in (0, 1) if written(arabic)]
    return f'<a{attrs} href="{here[0]}" data-ar-href="{here[-1]}" data-ar="{label[1]}">{label[0]}</a>' if here else ""


def articles_nav():
    return list_link(' class="arts"', ("Articles", "مقالات"))


def articles_footer():
    link = list_link("", ("Articles", "مقالات"))
    return f"<li>{link}</li>\n" if link else ""


def articles_section():
    both = [x for x in SHOWN if "en" in x and "ar" in x][:3]
    if not both:
        return ""
    pair = lambda article, key: (article["en"][key], article["ar"][key])
    items = "\n".join(
        f'<li><h3>{mark("a", pair(x, "title"), f""" href="{x["path"]}" data-ar-href="{ar_path(x["path"])}\"""")}</h3>{mark("p", pair(x, "description"))}</li>' for x in both
    )
    words = TEXT["articles"]
    return (
        f'<section class="band sol" id="articles"><div class="in">\n<div class="head">{mark("h2", words["title"])}{mark("p", words["description"])}</div>\n'
        f'<ul class="reads">\n{items}\n</ul>\n<a class="btn deep" href="{ARTICLES}">{mark("span", ("All articles", "كل المقالات"))}</a>\n</div></section>'
    )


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


def language_tags(path):
    en, ar = ADDRESS + path, ADDRESS + ar_path(path)
    return (
        f'<link rel="alternate" hreflang="en" href="{en}">\n<link rel="alternate" hreflang="ar" href="{ar}">\n<link rel="alternate" hreflang="x-default" href="{en}">'
    )


def address_tags(path):
    return f'<link rel="canonical" href="{ADDRESS}{path}" data-ar-href="{ADDRESS}{ar_path(path)}">\n' + language_tags(path)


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
        "articles": articles_section,
        "articles_nav": articles_nav,
        "articles_footer": articles_footer,
        "qr": qr,
        "host": lambda: urlparse(ADDRESS).netloc,
        "address": lambda: address_tags(path),
        "share": lambda: share_tags(path),
        "switch": lambda: f'<a class="lang" id="lang" href="{ar_path(path)}" data-ar-href="{path}" hreflang="ar" data-ar-hreflang="en" lang="ar" data-ar-lang="en" data-ar="English">العربية</a>',
    }
    page = page.replace("{{footer}}", parts["footer"]())
    return re.sub(r"\{\{(\w+)\}\}", lambda m: parts[m.group(1)](), page)


def translate_tag(tag, arabic):
    name, attrs, closing = tag.groups()
    pairs = [[m.group(1), next((x for x in m.groups()[1:] if x is not None), None)] for m in ATTR.finditer(attrs)]
    have = dict(pairs)
    if name == "html":
        return f'<html lang="{"ar" if arabic else "en"}" dir="{"rtl" if arabic else "ltr"}">'
    if name == "a" and "data-ar-href" not in have and re.split(r"[#?]", have.get("href") or "")[0] in (*PAGES.values(), ARTICLES):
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


def write(out, target, text):
    path = out / target
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build(out):
    for folder in (out, out / "ar"):
        for old in [folder / "articles.html", *(folder / "articles").glob("*.html")]:
            old.unlink(missing_ok=True)
    files = {"home": ("index.html", "ar.html"), "about": ("about.html", "ar/about.html"), "check": ("check.html", "ar/check.html")}
    for name, targets in files.items():
        page = resolve_whatsapp(fill(name))
        for arabic, target in enumerate(targets):
            write(out, target, translate(page, bool(arabic)))
    rows = [(ADDRESS + x, "") for name in IN_SEARCH for x in (PAGES[name], ar_path(PAGES[name]))]
    for arabic in (0, 1):
        if written(arabic):
            write(out, address(ARTICLES, arabic)[1:] + ".html", write_list(arabic))
            rows.append((ADDRESS + address(ARTICLES, arabic), max(x["date"] for x in written(arabic))))
        for article in written(arabic):
            write(out, address(article["path"], arabic)[1:] + ".html", write_article(article, arabic))
            rows.append((ADDRESS + address(article["path"], arabic), article["date"]))
    rows = "".join(f"  <url><loc>{x}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n" for x, d in rows)
    write(out, "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n')
    write(out, "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {ADDRESS}/sitemap.xml\n")
    print(f"Built for {ADDRESS} with {len(SHOWN)} articles")


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, out, **kwargs):
        self.out = out
        super().__init__(*args, **kwargs)

    def translate_path(self, path):
        name = urlparse(path).path.strip("/") or "index"
        for base in (self.out, HERE):
            for option in (base / name, base / f"{name}.html"):
                if option.is_file() and base in option.resolve().parents:
                    return str(option)
        return str(self.out / "missing")

    def log_message(self, *args):
        pass


if PREVIEW:
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder).resolve()
        build(folder)
        print(f"Open http://localhost:8000{ARTICLES} and press Ctrl+C to stop.")
        try:
            ThreadingHTTPServer(("127.0.0.1", 8000), partial(Preview, out=folder)).serve_forever()
        except KeyboardInterrupt:
            pass
elif len(sys.argv) == 1:
    build(HERE)
else:
    sys.exit("Use:  py build.py   or   py build.py preview")
