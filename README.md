# Mostafa Mahmoud's website

Static pages in English and Arabic. Each language has its own address: `/` and `/ar`, `/about` and `/ar/about`, `/check` and `/ar/check`.

## Changing the site

Edit the files in `src`, then run `py build.py`. It writes both languages, `sitemap.xml` and `robots.txt`. Don't edit `index.html`, `about.html`, `check.html`, `ar.html` or the `ar` folder by hand, because the next build replaces them.

- `src/home.html`, `src/about.html`, `src/check.html`: the pages. English is the text, and Arabic sits beside it in `data-ar`.
- `src/footer.html`: the footer of every page.
- `src/text.json`: courses, prices, topics and WhatsApp messages, always as `[English, Arabic]`. A price of `null` shows "Price on request".
- `site.json`: the site's address.

`src/about.html` is written by `build_page.py`, which is kept outside this repo.

## Visitor emails

`visit.js` reports each page view to n8n, which emails Mostafa. To stop the emails for your own visits, open any page once with `?me=1` in each browser you use. `?me=0` turns them back on.

## Moving to a new address

1. Change `address` in `site.json` and run `py build.py`. This updates the canonical, language and share tags, the address and QR code on the About page, `sitemap.xml`, `robots.txt`, the certificate links from `issue.py` and the check in `visit.js`. A new QR code needs `py -m pip install segno` once.
2. In the n8n workflow "Mostafa Website Visitors", change `site` in the "Label the Visit" step.
3. In the career PDF source, change `SITE` in `content.py`.
4. Keep the old address redirecting to the new one, so links and QR codes on certificates already given out still work.
5. Add the new address to Search Console and submit its sitemap.
