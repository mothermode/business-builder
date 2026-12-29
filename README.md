# business-builder (Launchwell)

Personalised digital product business builder, sold as Launchwell: The Complete Business Launch System. Private test build.

- `public/`: the Launchwell site (`/`), the free reveal (`/reveal`, `/reveal?demo=1` previews the result layout) and the pipeline lab (`/lab`)
- `api/reveal.py`: the free reveal (server-side prompt in `pipeline/reveal_prompt.txt`; drops any comparable the search did not cite)
- `pipeline/`: staged generation config (research, product plan, business guide, content, review, launch kit, setup, interactive edition)
- `engine/build.py`: PDF engine (structured content to designed HTML; Chromium makes the PDF). `edition` is `a4` or `phone`
- `engine/interactive.py`: interactive product engine (structured screens to a self-contained, mobile-first web product plus Add to Home Screen files); served by `api/interactive.py` as a zip
- `supabase/`: SQL to apply by hand (not applied automatically)
- `tests/fixtures/`: sample inputs for the engines (not customer content)

Secrets live in Vercel environment variables only (`OPENAI_API_KEY`, `STRIPE_SECRET_KEY`). Never commit keys.

## Switches (pipeline/config.json)
- `enabled`: the paid generation pipeline (lab). Off by default.
- `reveal_enabled`: the free reveal. Off by default. Each reveal makes one web-search call to the reveal model.
- `preview_enabled`: switches both on for Vercel previews only (previews sit behind Vercel login). Production ignores it.

## Before taking payments
- Vercel Pro: the Hobby plan is for personal, non-commercial use only.
- Apply `supabase/001_reveal_leads.sql` so reveal leads are saved.
- Apply `supabase/002_orders.sql` (orders). Checkout: `/checkout` page, `/api/checkout` (Stripe Checkout, A$149, price set on the server), `/welcome` confirms with `/api/order`, which re-checks the session with Stripe before recording it. Needs `STRIPE_SECRET_KEY` in Vercel; previews use `STRIPE_SECRET_KEY_TEST` (Stripe sandbox key) when it is set.
- Have the terms (ownership, no refunds, income disclaimer) checked by a lawyer or a template terms service.

## Builds closed (29 Dec 2026)

Abbi closed the checkout to focus on Mother Mode. `"builds_closed": true` in `pipeline/config.json` refuses payment and shows
"Builds are closed for now" across the site. To reopen: set it to false, set `CLOSED = false` in `supabase/functions/lw-emails/index.ts`
and redeploy that function, and switch the "Launchwell builds (daily)" scheduled task back on.

## Waitlist mode (Dec 2026)

The live site runs the free reveal with paid builds closed. To open builds:
1. `pipeline/config.json` → `"builds_open": true` (the checkout API refuses payment while false) and `"studio_enabled": true` (otherwise paid buyers reach a studio that says "The studio is not open yet").
2. `public/assets/status.json` → `{"builds_open": true}` (the reveal, checkout and homepage switch from the waitlist note to the buy button).
3. Supabase secret `LW_BUILDS_OPEN=1` for the `lw-emails` function (until then only the reveal email sends, without a buy button; follow-ups 1 to 3 wait).
4. Remove the "Builds open soon" notes on the homepage, then email the first-access list (reveal leads with consent).

## Website add-on (Dec 2026)

A$49, as an order bump on `/checkout` (a second Stripe line item, `metadata.website = yes`) or later from the Website tab
on the build page (`/api/member?f=website`). `engine/site.py` makes a one-page sales site from the build (no extra
writing), served at `/s/<product_token>/`, previewed at `/b/<token>/site-preview` and downloaded at `/b/<token>/site-download`.
Buy buttons go to her own checkout (`build.site.buy_url`, set on the build page); until then they open her free tool.
Domains are hers, bought and paid for separately. Needs `supabase/010_website.sql`.

## Buyer editor (Dec 2026)

`/b/<token>/edit` lets a buyer change her build herself: every piece of wording in the product, free tool, sales copy, 30 days of posts
and emails; hide, reorder and add sections; look, layout, her own colours and a logo (also used for the home screen icon); name,
tagline and price. `lib/editor.py` reshapes every edit onto the stored build, so ids, formulas, sources and structure can't be broken,
and the product must still render before it saves. Saves go through `bb_save_build` (`supabase/009_editor.sql`), which keeps the last
ten versions for Undo. The hosted product, quick start link, zip and PDF editions all render from the build JSON, so one save updates all of them.

## Bespoke products (Dec 2026, branch `bespoke-products`)

Each product is now designed for its own business idea and built as one self-contained HTML file (`pipeline/BUILD_TASK.md` section 3d;
the standard is `samples/bespoke/`). The file is the handover: the buyer downloads it from her build page and hosts it anywhere.
- `lib/custom.py`: finds every piece of wording, value, photo and colour in any product file, applies like-for-like edits, and
  checks a file before upload (`python3 -I scripts/validate_build.py --file product.html`).
- `/b/<token>/edit` is her editor for the file (`lib/custom_editor_page.py`); `/api/delivery?t=<token>&f=edit&part=build` is the older
  editor for sales copy, posts and emails.
- `/p/<product_token>/` is the starter link: live for 60 days from delivery, then a "this product has moved" page. Once she pastes
  her new address on her build page it forwards there for good.
- `/api/upload?ticket=...`: the build task uploads product files with a 45 minute ticket from `business_builder.upload_ticket`.
- Needs `supabase/012_bespoke_products.sql` (new tables and functions only). Builds made with the older engine are untouched.
- `python3 tests/local_server.py` runs it all locally against a stand-in database.
