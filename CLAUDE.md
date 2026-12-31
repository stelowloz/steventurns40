# How this site works

This repository is the live site at https://steventurns40.com, served by GitHub Pages from the `main` branch. A push to `main` is a deploy and goes live in about a minute.

## The lock

The site is locked behind one shared password that Steven gives his guests.

- `index.html` here is not readable source. It is a lock screen plus the real page, encrypted (AES-GCM, key made from the password with PBKDF2). The page is decrypted in the guest's browser. `404.html` is a copy of it, so keep the two identical.
- This repository is public. Never commit the readable page, the password, or anything made from the password. The password is not written anywhere in this repository. Ask Steven for it before rebuilding.
- The readable source is one HTML file (styles, markup and script, no doctype). It lives in Steven's private Claude artifact named "Steven Turns 40". If that is ever lost, recover it from the live page: `SITE_PASSWORD=... python3 tools/build.py --unlock index.html > source.html`.
- To publish a change: edit the source, then run `SITE_PASSWORD=... python3 tools/build.py source.html .` from the repository root. It rewrites `index.html` and `404.html`. Add `--plain FILE` to also write an unlocked copy for local checks, and keep that file and the source outside this repository.
- The build reuses the salt already in `index.html`, so devices that ticked "Remember me" stay unlocked across updates. Changing the password locks everyone out until they type the new one.
- The lock screen lives in `tools/build.py` (`LOCK`). It keeps its dark look in both themes. Never put a hint to the password on it.
- Not locked, so keep anything private out of them: the link preview (title, description and `img/share.jpg`, set in `tools/build.py`) and the photos in `img/`.
- `https://steventurns40.com/#lock` makes a device forget the password.

## Layout

- `index.html` and `404.html`: the locked page, see above.
- `tools/build.py`: wraps the source into a full page, encrypts it and writes the locked pages.
- `img/` holds the photos, JPEG, 1280px wide (the Tokyo panorama is 2000px).
- `img/share.jpg` is the link-preview card people see when the site is texted (the big ombre 40 on a dark background, with a thin ring and a few gold stars). Keep it after-dark and grown-up, not kids' party: no confetti, and keep it crisp, no glow or bloom. It is a generated graphic, not a photo, so it needs no credit. The `og:image` tags point at it with a `?v=` number (`SHARE` in `tools/build.py`); bump the number whenever the image changes so phones fetch the new one.
- `CNAME` and `.nojekyll` are required by GitHub Pages. Leave them alone.

## Where things live in the source

- Trip content is data near the top of the script: `LEGS`, `SHOTS`, `HOPS`, `JOIN`, `EAT`, `CHAPTERS` (the day-by-day text), `STAYS`, `CLOCK` (booking deadlines), `LINKS`, `FAQ` and `CREDITS`.
- Each day's photo and caption is set in `PH`, the calendar labels in `CAL`. Days without a photo get a text tile from `TILE`. Each `EAT` item carries the day it happens on, which links it to the Days page.
- The trip starts in May, so a day's number `d` is its June date, and it runs on below 1 for May: 0 is May 31 and -3 is May 28. `mon()` and `dnum()` turn that into a label, and `CAL` is an ordered list for the same reason.
- Colours are tokens on `:root`, with dark-theme values in the two dark blocks. Each destination has its own two-tone ombre, clearly different from the others (raspberry, teal, gold, plum, blue): `--jp`/`--jp2` through `--sg`/`--sg2`. Orange (`--th`/`--th2`) is no longer a destination; it is the brand accent that finishes the big 40. Blocks, chips, calendar cells and the map route all draw from them.
- The countdown is a split-flap departure board (`.board`, `setFlap`). It keeps its dark look in both themes.
- Pages are hash routes: `#trip`, `#days`, `#stays`, `#eats`, `#book`, `#rsvp`, `#faq`.
- RSVP posts to a Google Form (`RSVP_FORM`, `RSVP_FIELDS`) that feeds the Google Sheet "Steven Turns 40 RSVPs" in Steven's Drive. The form's five questions are Name, Legs joining, Here for, Note and Suggestions; keep the entry ids in step with it. Do not publish his phone number or email.
- Hotel price estimates live in `EST` (per hotel) and `RANGE` (per stop). They are rough June estimates, labelled as such on the page.
- A stay in `STAYS` with `booked:true` is one Steven has actually booked: its first column reads "Where we're staying" with a Booked badge in place of "Our pick". Only set it when he says a hotel is booked, and keep the Stays intro line and the booking clock in step.
- Entry rules live in `VISA`, shared by the FAQ answers and the Book page.

## House rules

- Never use em dashes in site copy.
- Keep the tone cheeky and warm. No "XL" jokes about turning 40.
- The look is midcentury modern: ombre blocks, chunky display type, TWA-era details. Destination colours must stay easy to tell apart. Do not bring back rainbow stripes.
- Mark dates as Confirmed or Estimated, and keep the wording honest about which is which.
- Every photo needs a line in `CREDITS` with its Wikimedia Commons file name, author and licence.
- Check both light and dark themes and a phone-width layout before pushing, on the unlocked copy and on the lock screen.
