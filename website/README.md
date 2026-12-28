# sparkleshield.com

A small static reference site for the Sparkle Shield, an Arduino shield with 70 full-color LEDs in a 7x10 matrix that Scotty Allen designed and sold as a solder-it-yourself kit in 2015 and 2016. It replaced the old Shopify store in December 2026 and keeps its information online for people who own a board.

Everything for the site lives in this `website/` folder; the paths below are relative to it.

## Layout

- `site/` - the publishable site: hand-written HTML, one stylesheet (`style.css`), media in `site/media/`. No build step, no JavaScript (except the animation editor, and a small script Cloudflare adds when serving the pages to hide the email address from scrapers).
- `site/editor/` - the Sparkle Shield animation editor: the owner's fork of the Piskel sprite editor (https://github.com/scottyallen/piskel), licensed under the GNU AGPL v3 (`site/editor/LICENSE.txt`). Copied from the fork's `gh-pages` branch at commit 989822576a62c6fcb844b09d06941f2c4e3e4171 (built 2016-09-22); `site/editor/NOTICE.txt` lists what was copied and changed. Its "Get public URL" feature does not work (the upload service is gone) and the button is hidden. `bin/check` does not scan this folder.
- `bin/check` - checks `site/` before publishing (internal links and images resolve, every image has alt text and dimensions, every page has a title, nothing points at Shopify). Python 3, standard library only.
- `BUILD-NOTES.md` - how the site was built from the store, what changed, and open questions.

## Preview locally

```sh
cd site && python3 -m http.server 8000
```

Then open http://localhost:8000/. Stop the server with Ctrl-C.

## Check

```sh
bin/check
```

## Deploy

The site is served by Cloudflare Pages at sparkleshield.com (project `sparkleshield`). It is deployed by hand: upload the contents of `site/` as the project's output directory, for example with `wrangler pages deploy site --project-name sparkleshield --branch main`. There is no build command and merging to this repository does not deploy anything. `site/_redirects` maps the old Shopify paths to the new pages, and `site/404.html` is served for missing pages.

## Sources

The text comes from copies of the Shopify store's pages saved on 2026-12-27, kept outside this repository. The images were downloaded from Shopify's CDN at full resolution the same day; the copies the site uses are in `site/media/`.

The Arduino library, example sketches and PCB files are in this repository's `arduino/` and `pcb/` folders.
