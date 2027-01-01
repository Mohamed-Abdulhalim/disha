# L&D Solutions website

Static pages in English and Arabic. Each language has its own address: `/` and `/ar`, `/about` and `/ar/about`, `/articles` and `/ar/articles`, `/check` and `/ar/check`, `/request` and `/ar/request`.

## Changing the site

Edit the files in `src`, then run `py build.py`. It writes both languages, `sitemap.xml` and `robots.txt`. Don't edit `index.html`, `about.html`, `check.html`, `articles.html`, `ar.html` or the `articles` and `ar` folders by hand, because the next build replaces them.

- `src/home.html`, `src/about.html`, `src/check.html`: the pages. English is the text, and Arabic sits beside it in `data-ar`.
- `src/footer.html`: the footer of every page.
- `src/text.json`: courses and topics, always as `[English, Arabic]`.
- `src/articles`: the articles, one file each. See Articles below.
- `site.json`: the site's address.

`src/about.html` is edited by hand like the other pages. Don't run the old `build_page.py`: it brings back an earlier About page.

## Launching soon page

While the site is on hold, the three redirects to `/soon` and `/ar/soon` in `vercel.json` send every page there, so nobody can reach the request form. To reopen the site, delete those three redirects and publish. `soon.html` and `ar/soon.html` are edited by hand.

## Requests

Every "ask" button opens `/request` with the right form and choice filled in. `src/request.json` holds the questions and answers, always as `[English, Arabic]`, and `src/request.html` is the page. In a page, `data-ask="company"` on a link opens that form.

`requests.gs` runs in the owner's Google account. It adds each request to a Google Sheet and emails him. Its web address goes in `requests` in `site.json`. While that is empty, the form is a test copy that sends nothing, so never publish it empty.

## Visitor emails

`visit.js` reports each page view to n8n, which emails the owner. To stop the emails for your own visits, open any page once with `?me=1` in each browser you use. `?me=0` turns them back on.

## Articles

The articles are at `/articles` in English and `/ar/articles` in Arabic. Each one is a file in `src/articles` that holds both languages, and the file's name is its address.

The top of the file is shared by both. `--- en ---` and `--- ar ---` start each language, with its title and other lines first, then an empty line, then the text.

- **Edit:** change the text in both languages and run `py build.py`. Add `updated: YYYY-MM-DD` under `published` to show the new date.
- **Add the trainer's story:** the line that starts with `[story]` says what fits there. Replace it with his words, in each language. It never shows on the site until then.
- **Hide or publish:** set `draft: yes` or `draft: no` at the top. A draft gets no page, no place in the lists and no line in the sitemap. When every article is a draft, the lists, the home page section and the menu links go too.
- **Add one:** copy a file, give it a short English name with hyphens, and change its lines. `course_link` is where the button goes, such as `/#course-CS`. `order` sorts articles with the same date.
- **One language only:** leave the other part out. That article shows in one list only, and the language button goes to the other list.
- **Home page:** the section shows the first three articles that have both languages.
- **See it first:** `py build.py preview` shows everything on your computer, with drafts and story places included.

The text takes `## heading`, `- list`, `1. list`, `**bold**` and `[words](link)`, with an empty line between blocks.

## Moving to a new address

1. Change `address` in `site.json` and run `py build.py`. This updates the canonical, language and share tags, the address and QR code on the About page, `sitemap.xml`, `robots.txt`, the certificate links from `issue.py` and the check in `visit.js`. A new QR code needs `py -m pip install segno` once.
2. In the n8n visitor-email workflow, change `site` in the "Label the Visit" step.
3. In the career PDF source, change `SITE` in `content.py`.
4. Keep the old address redirecting to the new one, so links and QR codes on certificates already given out still work.
5. Add the new address to Search Console and submit its sitemap.
