# Mostafa Mahmoud's website

Static pages in English and Arabic. Each language has its own address: `/` and `/ar`, `/about` and `/ar/about`, `/check` and `/ar/check`.

## Changing the site

Edit the files in `src`, then run `py build.py`. It writes both languages, `sitemap.xml` and `robots.txt`. Don't edit `index.html`, `about.html`, `check.html`, `ar.html` or the `ar` folder by hand, because the next build replaces them.

- `src/home.html`, `src/about.html`, `src/check.html`: the pages. English is the text, and Arabic sits beside it in `data-ar`.
- `src/footer.html`: the footer of every page.
- `src/text.json`: courses, prices, topics and WhatsApp messages, always as `[English, Arabic]`. A price of `null` shows "Price on request".
- `src/articles`: the articles, one file each. See Articles below.
- `site.json`: the site's address.

`src/about.html` is written by `build_page.py`, which is kept outside this repo.

## Visitor emails

`visit.js` reports each page view to n8n, which emails Mostafa. To stop the emails for your own visits, open any page once with `?me=1` in each browser you use. `?me=0` turns them back on.

## Articles

The articles are in Arabic only, at `/ar/articles`. Each one is a file in `src/articles`, and the file's name is its address.

- **Edit:** change the text and run `py build.py`. Add `updated: YYYY-MM-DD` under `published` to show the new date.
- **Add Mostafa's story:** the line that starts with `[story]` says what fits there. Replace it with his words. It never shows on the site until then.
- **Hide or publish:** set `draft: yes` or `draft: no` at the top. A draft gets no page, no place in the list and no line in the sitemap. When every article is a draft, the list and its menu links go too.
- **Add one:** copy a file, give it a short English name with hyphens, and change the lines at the top. `course_link` is where the button goes, such as `/ar#course-CS`. `order` sorts articles with the same date.
- **See it first:** `py build.py preview` shows everything on your computer, with drafts and story places included.

The text takes `## heading`, `- list`, `1. list`, `**bold**` and `[words](link)`, with an empty line between blocks.

## Moving to a new address

1. Change `address` in `site.json` and run `py build.py`. This updates the canonical, language and share tags, the address and QR code on the About page, `sitemap.xml`, `robots.txt`, the certificate links from `issue.py` and the check in `visit.js`. A new QR code needs `py -m pip install segno` once.
2. In the n8n workflow "Mostafa Website Visitors", change `site` in the "Label the Visit" step.
3. In the career PDF source, change `SITE` in `content.py`.
4. Keep the old address redirecting to the new one, so links and QR codes on certificates already given out still work.
5. Add the new address to Search Console and submit its sitemap.
