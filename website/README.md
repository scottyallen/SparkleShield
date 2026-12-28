# sparkleshield.com

A small static reference site for the Sparkle Shield, an Arduino shield with 70 full-color LEDs in a 7x10 matrix that Scotty Allen designed and sold as a solder-it-yourself kit in 2015 and 2016. It replaced the old Shopify store in December 2026 and keeps its information online for people who own a board.

Everything for the site lives in this `website/` folder; the paths below are relative to it.

## Layout

- `site/` - the publishable site: hand-written HTML, one stylesheet (`style.css`), media in `site/media/`. No build step, no JavaScript (except the animation editor, and two small scripts Cloudflare adds as it serves the pages: one that hides the email address from scrapers, and its cookie-free Web Analytics beacon).
- `site/editor/` - the Sparkle Shield animation editor: the owner's fork of the Piskel sprite editor (https://github.com/scottyallen/piskel), licensed under the GNU AGPL v3 (`site/editor/LICENSE.txt`). Copied from the fork's `gh-pages` branch at commit 989822576a62c6fcb844b09d06941f2c4e3e4171 (built 2016-09-22); `site/editor/NOTICE.txt` lists what was copied and changed. Its "Get public URL" feature does not work (the upload service is gone) and the button is hidden. `bin/check` does not scan this folder.
- `bin/check` - checks `site/` before publishing (internal links and images resolve, every image has alt text and dimensions, every page has a title, nothing points at Shopify). Python 3, standard library only.
- `bin/verify-live` - checks that the live site serves what is in `site/` (every file fetched and compared, the 404 page, the redirects). Python 3, standard library only.
- `BUILD-NOTES.md` - how the site was built from the store, what changed, and open questions.

## Preview locally

```sh
cd site && python3 -m http.server 8000
```

Then open http://localhost:8000/. Stop the server with Ctrl-C.

## Check

```sh
bin/check          # the pages in site/, before publishing
bin/verify-live    # the live site against site/, after publishing
```

`bin/check` runs on every pull request that touches `website/` (`.github/workflows/website.yml` at the top of the repository).

## Deploy

The site is served by Cloudflare Pages at sparkleshield.com (project `sparkleshield`), and merging to `master` deploys it. When a merge touches `website/`, the `website` workflow runs `bin/check`, uploads `site/` to the Pages project with `wrangler pages deploy`, then runs `bin/verify-live` against sparkleshield.com and fails if the live site does not match. There is no build command. To redeploy without a change, run the workflow by hand on `master` (Actions, "website", "Run workflow").

The deploy job reads two secrets, `CLOUDFLARE_API_TOKEN` (a token allowed to edit Cloudflare Pages) and `CLOUDFLARE_ACCOUNT_ID`. They live in the repository's `production` environment (Settings, Environments), which only accepts the `master` branch, so a workflow run from any other branch or from a fork cannot read them. Do not copy them to repository-level secrets: those are readable by a workflow on any branch.

## Sources

The text comes from copies of the Shopify store's pages saved on 2026-12-27, kept outside this repository. The images were downloaded from Shopify's CDN at full resolution the same day; the copies the site uses are in `site/media/`.

The Arduino library, example sketches and PCB files are in this repository's `arduino/` and `pcb/` folders.
