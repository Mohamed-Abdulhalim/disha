import html
import json
import re
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
SRC = HERE / "src"
PREVIEW = sys.argv[1:] == ["preview"]
SITE = json.loads((HERE / "site.json").read_text(encoding="utf-8"))
ADDRESS = SITE["address"].rstrip("/")
TEXT = json.loads((SRC / "text.json").read_text(encoding="utf-8"))
REQUEST = json.loads((SRC / "request.json").read_text(encoding="utf-8"))
TOPICS = {}
PAGES = {"home": "/", "about": "/about", "design": "/course-design", "community": "/community", "check": "/check", "request": "/request", "app": "/app", "offline": "/offline"}
IN_SEARCH = ["home", "design", "community", "about", "app"]
ARTICLES = "/articles"
LANGUAGES = ["en", "ar"]
NAME = ["L&D Solutions", "L&D Solutions"]
MONTHS = "January February March April May June July August September October November December".split()
AR_MONTHS = "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر".split()
TAG = re.compile(r"""<([a-zA-Z][\w-]*)((?:\s+[^\s=>"'/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'>]+))?)*)\s*(/?)>""")
ATTR = re.compile(r"""([^\s=>"'/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+)))?""")
CODE = re.compile(r"<(script|style)\b.*?</\1>", re.S)
esc = lambda s: html.escape(str(s), quote=True)
digits = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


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


def topic_key(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def request(kind, name=None, choice=None):
    path = f"/request?for={kind}"
    if name == "other":
        path += "&topic=other"
    elif name:
        key = topic_key(name[0])
        known = TOPICS.get(key, [None] * 3)
        TOPICS[key] = [*name, choice if choice is not None else known[2]]
        path += f"&topic={key}"
    return f'href="{esc(path)}" data-ar-href="{esc(ar_path(path))}"'


def choices(field, kind):
    box = "checkbox" if field["type"] == "many" else "radio"
    return "".join(
        f'<label><input type="{box}" name="{field["name"]}" value="{esc(x[0])}">{mark("span", x)}</label>' for x in field["options"]
    )


def course_options():
    options = [mark("option", ("Choose a course", "اختار كورس"), ' value=""')]
    groups = [(x["title"], [c["name"] for c in x["courses"]]) for x in TEXT["groups"]] + [(x["title"], x["topics"]) for x in TEXT["tracks"]]
    for title, names in groups:
        inside = "".join(mark("option", x, f' value="{topic_key(x[0])}"') for x in names)
        options.append(f'<optgroup label="{esc(title[0])}" data-ar-label="{esc(title[1])}">{inside}</optgroup>')
    options.append(mark("option", ("A course that isn’t listed", "كورس مش موجود هنا"), ' value="other"'))
    return "".join(options)


def request_field(field, kind):
    field = REQUEST["when"] if field == "when" else field
    need = " data-required" if field.get("required") else ""
    note = "" if need else f' {mark("small", ("(optional)", "(اختياري)"))}'
    start = f'data-field="{field["name"]}" data-type="{field["type"]}"{need}'
    label = mark("span", field["label"]) + note
    if field["type"] in ("one", "many"):
        if field["type"] == "many" and need:
            label += " " + mark("small", ("(choose all that apply)", "(ممكن تختار أكتر من واحدة)"))
        return f'<fieldset {start}><legend>{label}</legend><div class="opts">{choices(field, kind)}</div></fieldset>'
    if field["type"] == "course":
        which = mark("label", ("Which topic?", "موضوع إيه؟"), ' for="f-which"')
        return (
            f'<div class="field" {start}><label for="course">{label}</label><select id="course" name="course">{course_options()}</select></div>'
            f'<div class="field" data-field="which" id="which" hidden>{which}<input type="text" id="f-which" name="which" maxlength="200"></div>'
        )
    name = f'f-{kind}-{field["name"]}'
    return f'<div class="field" {start}><label for="{name}">{label}</label><textarea id="{name}" name="{field["name"]}" maxlength="3000" dir="auto"></textarea></div>'


def request_form():
    kinds = "".join(
        f'<label><input type="radio" name="kind" value="{k}"{" checked" if k == "company" else ""}>{mark("span", x["label"])}</label>' for k, x in REQUEST["kinds"].items()
    )
    parts = [f'<fieldset class="kinds">{mark("legend", ("What is it about?", "الطلب عن إيه؟"))}<div class="opts">{kinds}</div></fieldset>']
    parts.append(f'<div class="about" id="about" hidden><div>{mark("small", ("You asked about", "سألت عن"))}<b id="about-name"></b></div>{mark("button", ("Remove", "شيله"), " type=\"button\" id=\"about-off\"")}</div>')
    for kind, text in REQUEST["kinds"].items():
        fields = "\n".join(request_field(x, kind) for x in REQUEST["fields"][kind])
        parts.append(f'<div data-kind="{kind}"{"" if kind == "company" else " hidden"}>{mark("p", text["intro"], " class=\"intro\"")}\n{fields}\n</div>')
    return "\n".join(parts)


def script(value):
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def bars(level):
    if not level:
        return ""
    rects = ""
    for i in range(1, 5):
        kind = ' class="in1"' if i < level else ' class="now"' if i == level else ""
        rects += f'<rect x="{(i - 1) * 7}" y="{22 - i * 5.5:g}" width="5" height="{i * 5.5:g}" rx="2"{kind}/>'
    return f'<svg class="lvl" viewBox="0 0 27 22" aria-hidden="true">{rects}</svg>'


def course_block(course, icon):
    name = course["name"]
    joined = [re.sub(r" (\d)$", "\u00a0\\1", x) for x in name]
    topics = "".join(mark("li", x) for x in course["topics"])
    ask = request("course", name)
    link = lambda kind, target, label: f'<a class="btn {kind}" {target}>{icon}{mark("span", label)}</a>'
    return (
        f'<details id="course-{course["code"]}"><summary><b>{bars(course.get("level"))}{mark("span", joined)}</b>{mark("span", course["who"])}'
        f'<i></i></summary>'
        f'<div class="body"><div class="more"><ul>{topics}</ul><div class="go">'
        f'{link("deep", ask, TEXT["labels"]["mine"])}{link("line", request("company", name), TEXT["labels"]["firm"])}</div></div></div></details>'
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
        items = "".join("<li>" + mark("a", x, f' {request("course", x)}') + "</li>" for x in track["topics"])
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


def hard(article, arabic):
    return f'<span class="hard">{TEXT["articles"]["hard"][arabic]}</span>' if article.get("hard") == "yes" else ""


def article_list(articles, tag, arabic):
    rows = []
    for article in articles:
        text = article[LANGUAGES[arabic]]
        rows.append(
            f'<li>{hard(article, arabic)}<{tag}><a href="{address(article["path"], arabic)}">{esc(text["title"])}</a></{tag}>'
            f'<p>{esc(text["description"])}</p><small>{day(article["published"], arabic)}</small></li>'
        )
    return "\n".join(rows)


def article_page(template, text, path, kind, arabic, paired, data="", **parts):
    footer = (SRC / "footer.html").read_text(encoding="utf-8").strip()
    parts = {
        "title": esc(text["title"]), "description": esc(text["description"]), "url": ADDRESS + address(path, arabic), "site": ADDRESS,
        "name": esc(NAME[arabic]), "kind": kind, "data": data, "style": (SRC / "article-style.html").read_text(encoding="utf-8").strip(),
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
        "author": {"@type": "Organization", "name": NAME[arabic], "url": ADDRESS + address("/about", arabic)},
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def write_article(article, arabic):
    text, words = article[LANGUAGES[arabic]], TEXT["articles"]
    others = [x for x in written(arabic) if x is not article][:3]
    more = f'<section class="band more"><div class="in"><h2>{words["more"][arabic]}</h2><ul class="list">\n{article_list(others, "h3", arabic)}\n</ul></div></section>' if others else ""
    dates = f'<span>{day(article["published"], arabic)}</span>'
    if article.get("updated"):
        dates += f'<span>{words["updated"][arabic]} {day(article["updated"], arabic)}</span>'
    page = article_page(
        "article.html", text, article["path"], "article", arabic, "en" in article and "ar" in article, article_data(article, arabic), dates=dates,
        body=article_body(text["body"], arabic), course=esc(text["course"]), course_text=esc(text["course_text"]),
        course_link=esc(article["course_link"]), ask=request("other", [article.get(x, text)["title"] for x in LANGUAGES]), more=more, hard=hard(article, arabic),
        ask_text=words["send"][arabic] if article.get("hard") == "yes" else ("Ask us a question", "اسألنا سؤال")[arabic],
    )
    if article.get("hard") == "yes":  # the question button comes first on these
        page = re.sub(r'<a class="btn" (href="[^"]*#companies")', r'<a class="btn line" \1', page).replace('<a class="btn line" href="/request?for=other&amp;topic', '<a class="btn" href="/request?for=other&amp;topic').replace('<a class="btn line" href="/ar/request?for=other&amp;topic', '<a class="btn" href="/ar/request?for=other&amp;topic')
    return page


def write_list(arabic):
    text = {x: TEXT["articles"][x][arabic] for x in ("title", "description")}
    return article_page("articles.html", text, ARTICLES, "website", arabic, bool(written(1 - arabic)), list=article_list(written(arabic), "h2", arabic), invite=TEXT["articles"]["invite"][arabic], ask=request("other"), ask_text=TEXT["articles"]["send"][arabic])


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
        f'<li>{mark("span", TEXT["articles"]["hard"], " class=" + chr(34) + "hard" + chr(34)) if x.get("hard") == "yes" else ""}<h3>{mark("a", pair(x, "title"), f""" href="{x["path"]}" data-ar-href="{ar_path(x["path"])}\"""")}</h3>{mark("p", pair(x, "description"))}</li>' for x in both
    )
    words = TEXT["articles"]
    return (
        f'<section class="band sol" id="articles"><div class="in">\n<div class="head">{mark("h2", words["title"])}{mark("p", words["description"])}</div>\n'
        f'<ul class="reads">\n{items}\n</ul>\n<div class="asks">{mark("p", words["invite"])}<div class="two"><a class="btn deep" {request("other")}>{mark("span", words["send"])}</a><a class="btn line" href="{ARTICLES}">{mark("span", ("All articles", "كل المقالات"))}</a></div></div>\n</div></section>'
    )


def qr():
    path = SRC / "qr.svg"
    svg = path.read_text(encoding="utf-8").strip()
    if f'data-address="{ADDRESS}"' not in svg:
        try:
            import segno
        except ImportError:
            sys.exit("The address changed, so the QR code needs a new drawing. Run: py -m pip install segno, then py build.py again.")
        drawn = segno.make(ADDRESS, error="m").svg_inline(border=2, dark="#230a0e", omitsize=True)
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
        "course": lambda: (SRC / "course.html").read_text(encoding="utf-8").strip(),
        "courses": lambda: courses(icon.group()),
        "tracks": tracks,
        "articles": articles_section,
        "articles_nav": articles_nav,
        "articles_footer": articles_footer,
        "qr": qr,
        "request": request_form,
        "request_to": lambda: script(SITE.get("requests", "")),
        "request_topics": lambda: script(TOPICS),
        "community_to": lambda: script(SITE.get("community", "")),
        "community": lambda: script(json.loads((SRC / "community.json").read_text(encoding="utf-8"))),
        "host": lambda: urlparse(ADDRESS).netloc,
        "address": lambda: address_tags(path),
        "share": lambda: share_tags(path),
        "switch": lambda: ("" if name in ("app", "offline", "request", "check") else TO_APP) + f'<a class="lang" id="lang" href="{ar_path(path)}" data-ar-href="{path}" hreflang="ar" data-ar-hreflang="en" lang="ar" data-ar-lang="en" data-ar="English">العربية</a>',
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
    if "data-ask" in have or "data-topic" in have:
        raise SystemExit(f"Unresolved request link in {name}")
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


def resolve_requests(page):
    page = re.sub(r'data-ask="(\w+)(:other)?"', lambda m: request(m.group(1), m.group(2) and "other"), page)
    count = iter(range(99))

    def topic(m):
        return m.group().replace("data-topic", request("ai", (html.unescape(m.group(2)), html.unescape(m.group(1))), next(count)))

    return re.sub(r'<a data-topic [^>]*data-ar="([^"]*)">([^<]*)</a>', topic, page)


TO_APP = '<a class="get-app to-app" href="/app" data-ar="حمّل التطبيق">Get the app</a>\n'
APP = """<link rel="manifest" href="/app.webmanifest" data-ar-href="/app-ar.webmanifest">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="L&amp;D Solutions">
<meta name="apple-mobile-web-app-status-bar-style" content="black">
<script src="/app.js" defer></script>
<style>
.top a.to-app{gap:8px;padding:0 15px;border:1px solid #eccd91;border-radius:6px;color:#eccd91;font-weight:700;font-size:15px}.top a.to-app:hover{background:#eccd91;color:#3e151c}
.to-app::before{content:"";flex:none;width:12px;height:20px;border:2px solid;border-radius:4px;background:linear-gradient(currentColor,currentColor) 50% calc(100% - 2px)/4px 2px no-repeat}
.top a.to-app,.top .in:has(.to-app) .lang,.top .in:has(.to-app) nav a{flex:none}
@media(max-width:1319px){.top .in:has(.to-app) a.ask{display:none}}
@media(min-width:1320px){.top .in:has(.ask){gap:16px;max-width:1280px}.top .in:has(.ask) nav{gap:16px}}
@media(min-width:861px) and (max-width:1200px){.top .in:has(.to-app) nav a:nth-child(3),.top .in:has(.to-app) nav a:last-child{display:none}.top .in:has(.to-app){gap:14px}.top .in:has(.to-app) nav{gap:14px}}
@media(max-width:860px){.top .in:has(.to-app) nav{display:none}}
@media(max-width:420px){.top a.to-app{padding:0 12px;font-size:14px}.to-app::before{display:none}.top .in:has(.to-app) .lang{padding:0 11px!important;font-size:14px!important}.top .in:has(.to-app){gap:10px}}
@media(max-width:379px){.top .in:has(.to-app) .me{gap:8px}.top .in:has(.to-app) .me svg{width:28px}.top .in:has(.to-app) .me span{font-size:14px}.top .in:has(.to-app){padding-inline:14px}}
@media(max-width:350px){.top .in:has(.to-app) .me span{display:none}}
</style>
</head>"""


def translate(page, arabic):
    page = page.replace("</head>", APP, 1)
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
    files = {"home": ("index.html", "ar.html"), "about": ("about.html", "ar/about.html"), "design": ("course-design.html", "ar/course-design.html"), "community": ("community.html", "ar/community.html"), "check": ("check.html", "ar/check.html"), "app": ("app.html", "ar/app.html"), "offline": ("offline.html", "ar/offline.html")}
    for name, targets in files.items():
        page = resolve_requests(fill(name))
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
    page = fill("request")
    for arabic, target in enumerate(("request.html", "ar/request.html")):
        write(out, target, translate(page, bool(arabic)))
    rows = "".join(f"  <url><loc>{x}</loc>{f'<lastmod>{d}</lastmod>' if d else ''}</url>\n" for x, d in rows)
    write(out, "sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rows}</urlset>\n')
    write(out, "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {ADDRESS}/sitemap.xml\n")
    print(f"Built for {ADDRESS} with {len(SHOWN)} articles")
    if not SITE.get("requests"):
        print("The request form is a test copy: add \"requests\" to site.json before publishing.")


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
