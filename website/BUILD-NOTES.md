# Build notes

Built 2026-12-27 from saved copies of sparkleshield.myshopify.com, and live at sparkleshield.com since that evening. These notes were written during the build and are kept as a record; paths such as `mirror/raw/` refer to an archive of the old store that is not in this repository.

## Status

- `bin/check`: OK, 6 pages, 29 images, 225 references, no failures. The vendored editor in `site/editor/` is not scanned (it is third-party code), but links from our pages into it are checked. The script was run against deliberately broken copies and caught every planted fault (missing file, missing alt, missing dimensions, empty title, dangling `#fragment`, a `cdn.shopify.com` URL, and a missing `/editor/` page or `NOTICE.txt`).
- Pages were rendered with headless Chrome, at desktop width and at 375 px (in an iframe, because headless Chrome will not go below 500 px), in both light and dark mode.

## Pages

| Page | Path | Words in main text | Images |
|------|------|------|------|
| Home | `site/index.html` | 670 | 6 (hero, 4 gallery photos incl. the GIF, CC badge) |
| Instructions | `site/instructions/index.html` | 2526 | 22 + YouTube embed |
| Animation editor | `site/animation-editor/index.html` | 490 | 0 |
| About | `site/about/index.html` | 758 | 1 (portrait) |
| Contact | `site/contact/index.html` | 76 | 0 |
| Not found | `site/404.html` | 37 | 0 |
| The editor itself | `site/editor/` | vendored Piskel build | |

Also: `style.css` (one file, system fonts, light and dark via `prefers-color-scheme`), `favicon.svg` and `favicon.png` (the 7x10 LED grid in rainbow colors on black, drawn from the board itself), `robots.txt`, `sitemap.xml` (5 absolute URLs), `_redirects`.

Design: a black header band like the board's soldermask, with a 10x7 grid of colored dots as the logo and a thin rainbow rule under it. Everything else is quiet: serif body text (Charter, falling back to Georgia), sans-serif headings, a 38rem text column, photos up to 46rem. Each heading has an id and a `#` link; the instructions page opens with a linked table of contents. Every image has width and height attributes and links to its full-size file.

The shared header and footer are copied into each page. To change them, edit every HTML file (there are six, not counting the editor).

## Media

27 files downloaded from Shopify (all 27 at the original resolution: the size suffix removed, original served every time, no 429s with 4.5 s between requests), plus the Creative Commons badge from creativecommons.org and Mitch Altman's Soldering is Easy PDF from mightyohm.com. Archive: `mirror/media/`, 30 files including `_download-log.json`, 6.8 MB. The site's copies: `site/media/`, 29 files, 6.1 MB, renamed to lowercase with hyphens.

- Only one photo is wider than 1600 px: `IMG_0543.jpg` (4752x3168, 854 KB). The site shows `img-0543-1600.jpg` (1600x1067, 176 KB) and links to the original.
- Everything else was uploaded to Shopify at 1024 px wide or smaller (the store re-sized them on upload), so 1024 px is the largest that exists. Nothing was recompressed.
- `giphy-1.gif` (480x270, 46 frames, 3.1 MB) is copied byte for byte as `sparkle-shield-animation.gif`.
- The Soldering is Easy PDF is archived in `mirror/media/` but not copied into the site; the site links to it on mightyohm.com, where it is still served.
- Nothing failed.

## What was left out

- Store machinery: cart, price ($25.00), the sold-out variant picker, sign in and account links, share buttons (Facebook, Twitter, Pinterest, Fancy, Google+), "Powered by Shopify".
- The blog ("News", one post "First Post"): Shopify boilerplate.
- `pages/frontpage`: Shopify placeholder text ("Write a few sentences to tell people about your store...").
- The Twitter link on the Contact page and in the footer (see below). The About page keeps his sentence mentioning @scottyallen on twitter, as written.

## Changes to the owner's text

The wording of the product description, instructions and About page is as written, including the three sentences with the email address. The owner is setting up forwarding for scotty@sparkleshield.com, so those sentences are back to exactly what the store said (checked against `mirror/raw/`):

- Instructions, Parts: "If you're missing something, send me an email at scotty@sparkleshield.com, and I'll do what I can to make things right."
- Instructions, Troubleshooting: "Still having trouble? Email me at scotty@sparkleshield.com, and I'll do my best to help you. ..."
- About, last line: "If you want to say hi, you can find me at @scottyallen on twitter, or scotty@sparkleshield.com."

The only markup change in those sentences: the address is now a `mailto:` link (the store printed it as plain text). No JavaScript obfuscation.

Note on the live site: Cloudflare's Email Address Obfuscation is switched on for sparkleshield.com, so the pages as served replace the address with a placeholder plus a small Cloudflare script that restores it in the browser, to keep it away from scrapers. That happens at Cloudflare; the files in this repository contain the plain address and no script.

Other changes:

1. **Broken links fixed:**
   - Arduino Getting Started guides: the three URLs were run together with no spaces; they are now a list. Windows and Mac point at their current docs.arduino.cc addresses (the old ones redirect there); the Linux one (`playground.arduino.cc/Learning/Linux`) now lands on the playground home page, so it points at `docs.arduino.cc/software/ide-v1/tutorials/Linux`.
   - Troubleshooting: the Markdown-style "(Arduino troubleshooting guide)[url]" is now a normal link.
   - The External power and Chaining headings were links into `github.com/scottyallen/BlinkyShield/blob/master/instructions.md`, which is now a 404 (that repo holds only a README saying it moved). The links were dropped; the text of both sections is already on the page.
   - LoL Shield (`jimmieprodgers.com/kits/lolshield/`) is a 404, so it points at the Wayback Machine copy from January 2016.
   - Arduino troubleshooting guide: `arduino.cc/en/Guide/Troubleshooting` now lands on the Arduino support home page, so it points at the Wayback Machine copy from January 2017.
   - hyperboleandahalf.blogspot.sg became .com; mightyohm and creativecommons links became https; the Adafruit NeoPixel Shield link uses its current `/product/1430` path.
   - Library download: `.../blob/master/arduino/SparkleShield.zip?raw=true` became the equivalent `.../raw/master/arduino/SparkleShield.zip`.
2. **HTML damage cleaned up:** stray `<meta charset>` tags and `style` attributes in the body, empty paragraphs and an empty `<h3>`, and paragraphs forced to `display: inline`. The "Optional:" tools heading is now a sub-heading of "What tools/supplies do you need?" (same words).
3. **Placeholders kept as written but styled** (grey italic) so they read as notes: "[photo of one led placed]", "[photo of what a solder bridge looks like]", and five photo notes in External power. The two "TODO" values in External power (maximum brightness, supply amps) are left as written.
4. **Alt text rewritten** for every image to describe what the photo shows (the store's alt text was often empty, and one was wrong: the stackable headers photo was labelled "Nonstackable headers").
5. **The About portrait** now links to the full-size photo instead of to appmonsta.com (AppMonsta stays linked in the text).
6. **Added, not the owner's words:** the home page intro and "no longer made" note, the at-a-glance facts (all taken from his description and parts list), the onward links, the table of contents, the YouTube text link, the Animation editor page, the Contact page wording and the 404 page.
7. No em-dashes were found in his text.

The Contact page now reads: "Email: scotty@sparkleshield.com" (a `mailto:` link), then a paragraph saying questions and help with building or programming go to that address (with the advice, from his troubleshooting text, to include photos of both sides of the board), then "Bugs in the Arduino library, the example sketches or the board files: open an issue on the Sparkle Shield GitHub repository." Nothing on the site says the address is dead any more.

The YouTube video (Adafruit's desoldering video) is on the Instructions page under Desoldering, where the store had it, embedded from youtube-nocookie.com with a plain link. It is not on the home page: it is a general desoldering tutorial, not a video of the Sparkle Shield, and the store had no product video.

## Animation editor

**What it is.** `github.com/scottyallen/piskel` is a fork of Piskel with four commits on top of a January 2016 upstream (926 upstream commits behind). The changes that matter: new sprites default to 10x7, and the GIF export panel has a "Download header file" button that writes an Arduino `.ino` sketch (frames as a PROGMEM byte array, brightness 16, 200 ms per frame, drawn through `SparkleShield.set()`). The last commit (2016-09-22) reorders the sketch so it compiles on a Russian-locale Windows setup.

**Now hosted in this site at `/editor/`.** Copied from the fork's `gh-pages` branch, commit `989822576a62c6fcb844b09d06941f2c4e3e4171` ("Deploy", 2016-09-22), the build of master commit `cb9b79b57f5054a29bce47511485d42ffd8d69ed`.

- **License:** GNU Affero General Public License v3 or later (the fork's `LICENSE` file and README say so; it is not Apache). Copied as `site/editor/LICENSE.txt` (`.txt` so it is served as text). `site/editor/NOTICE.txt` records the origin, the commit, what was copied, and what was changed. The `gh-pages` branch has no license file of its own; the license came from the fork's master. AGPL section 13 asks for the source to be offered to users: the editor's header bar has a "Source (AGPL)" link to the fork, and the Animation editor page links to it as well.
- **What was copied (63 files, 0.9 MB):** `index.html`, the 2016-09-22 minified script and stylesheet, `css/fonts/`, `img/` (except `img/unused/`), and `js/lib/gif/gif.ie.worker.js`. Left out: the 2016-01-13 build, the unminified 2016-09-22 script (only loaded if the page URL contains "pack"), `piskelapp-partials/`, `logo.png`, `CNAME`.
- **What was changed, in `index.html` only:** a comment at the top recording origin, license and changes; the page title and icon; a header bar with "Sparkle Shield: about this editor" (back to `/animation-editor/`) and "Source (AGPL)"; a CSS rule hiding the "Get public URL" button. Nothing in the script was changed.
- **The minified script's third-party libraries** (jQuery, jQuery UI, Bootstrap, Q, gif.js, JSZip, zlib.js, Spectrum, TinyColor, setImmediate) had their license comments stripped by the 2016 build. They are in the fork's unminified sources; NOTICE.txt says so.

**Outside hosts.** Searched the HTML, CSS, script and worker for every URL:
- `piskel-imgstore-b.appspot.com`: the "Get public URL" upload. Only contacted when that button is clicked; the button is now hidden. The service returns 404.
- `piskelapp.com`: a plain link in the save panel ("Login to piskelapp.com to save and share your sprites online"). Not contacted on load; left as it is, and the Animation editor page says it does not apply.
- The other URLs are inside CSS and script comments (GitHub, apache.org, w3.org and so on) and are never requested.
- No analytics, fonts, trackers or sharing scripts. Nothing needed removing.

**Verified on the owner's preview server (http://127.0.0.1:8793), not started or stopped by me:**
- `curl`: all 64 files under `/editor/` return 200 with sensible types (text/html, text/css, text/javascript, image/png, font/woff, font/ttf, application/vnd.ms-fontobject, image/svg+xml, text/plain). Every `url()` in the stylesheet points at a file that exists.
- Headless Chrome (one instance, driven over the DevTools protocol): the editor starts with a 10x7 canvas ("[10x7]" in the status bar). Requests on load went only to 127.0.0.1:8793, plus `data:` URLs. No failed requests. The console shows two warnings from the 2016 code, neither a failed request: "Permissions policy violation: unload is not allowed in this document" and a color-input warning about the value "!".
- **Export verified.** In the same session I drew two frames (red at the top-left pixel and green at the top-right of frame 1, blue at the bottom-left of frame 2), opened the export panel and clicked "Download header file". It saved `New Piskel.ino` (183 lines): `#include <FastLED.h>`, `#include <SparkleShield.h>`, `#define BRIGHTNESS 16`, `const byte frames[] PROGMEM` with 420 values (2 frames x 70 LEDs x RGB), `int num_frames = 2;`, then `SparkleShield sparkle;`, `LoadFrame`, `DrawFrame` (which calls `sparkle.set(kMatrixWidth - x - 1, y, CRGB(...))`), `loop()` with `sparkle.show()` and `delay(200)`, and `setup()` with `sparkle.setBrightness(BRIGHTNESS)`. The three colored pixels are in the right places. Everything it uses (`kMatrixWidth`, `kMatrixHeight`, `set(x, y, CRGB)`, `show()`, `setBrightness()`) is declared in the library's `SparkleShield.h`, and its shape matches the library's FirstLight example. Not compiled: arduino-cli is not installed here.
- **Gotcha found:** pixels left transparent are exported as a color not otherwise used in the drawing (yellow, 255,255,0, in the test), not black, so they light up. The Animation editor page tells people to fill dark pixels with black.

**Upstream Piskel** (piskelapp.com, maintained, last commit 2026-12-21) draws at 10x7 and exports GIF, PNG, ZIP and a C file (`uint32_t` hex per pixel), but has no Sparkle Shield sketch export. Its `.piskel` format is the same model version (2) as the fork's, so files move between them. The page keeps that note.

## Twitter

Checked `https://twitter.com/scottyallen` once. It redirects to x.com and returns HTTP 200, but X serves the same JavaScript shell for live, suspended and missing accounts, so the response does not show whether the account exists. It is not linked anywhere; the About page keeps the owner's own sentence that mentions the handle.

## Other findings

- **License mismatch, settled 2026-12-28.** The store and the board's silkscreen said CC BY-SA 4.0 for "the design and code", while the SparkleShield repo's `LICENSE` file and the library's source headers say GPLv2. The owner decided: the board design is CC BY-SA 4.0 and the Arduino library and example code are GPLv2. The home page and the repository README now say so.
- The SparkleShield repo README sends people to "http://sparkleshield.com", which is correct again now that this site is live.
- `piskel.sparkleshield.com` was set as the custom domain on the fork's GitHub Pages, with no DNS record behind it. The owner had it removed on 2026-12-28; the fork's own Pages copy of the editor is at scottyallen.github.io/piskel.
- Cloudflare adds its Web Analytics beacon (a script from static.cloudflareinsights.com, no cookies) to some page responses. It was switched on by Cloudflare when the domain was added, not by anything in this repository.

## Decisions for the owner

1. ~~The license~~ Decided 2026-12-28: board design CC BY-SA 4.0, Arduino library and example code GPLv2.
2. ~~The TODOs and photo placeholders~~ Decided 2026-12-28: they stay as written.
3. ~~The Pages custom domain on the fork~~ Removed 2026-12-28.

## How it was made

Page bodies were written as fragments and wrapped in the shared header and footer by a one-off script in the session scratch directory (it also read each image's real dimensions). That script is not part of the site; the committed HTML is the source from here on.

## Renamed at the owner's request (2026-12-27)

The store's instructions page still called the board the "Blinky Shield" in ten places and "blinkyshield" in one (its name before it was renamed). The owner asked for it to be the Sparkle Shield throughout, so all eleven were changed on the instructions page, and the note explaining the old name was removed. The saved store pages in `mirror/raw/` keep the original wording.
