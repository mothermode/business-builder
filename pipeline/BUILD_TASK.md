# Launchwell build task

Runs every hour as a scheduled Claude task. Supabase project `goijnhetzacyypvgsrko`, schema `business_builder`.
Repo: github.com/mothermode/business-builder (clone it; `scripts/validate_build.py` checks every build).

## 1. Paid orders still in the studio

```sql
select id, first_name, email, stripe_session_id
from business_builder.build_queue
where status = 'paid' and studio_done_at is null and livemode
  and created_at < now() - interval '1 hour'
  and coalesce((meta->>'studio_reminded')::bool, false) = false;
```

For each, send one email from `Launchwell <hello@launchwellco.com>` via Resend:
subject "Your build studio is waiting", body: one warm line, a button to
`https://launchwellco.com/studio?session_id=<stripe_session_id>`, and "Reply to this email if anything is stuck."
Then `update business_builder.orders set meta = meta || '{"studio_reminded":true}' where id = '<id>'`.

## 2. Orders ready to build

```sql
select id, first_name, email, access_token, livemode, answers, reveal, studio, meta, website
from business_builder.build_queue
where status = 'studio_done' order by studio_done_at limit 3;
```

Skip test orders (`livemode` false) unless this run was asked to build one. Mark each one `status = 'building'` before starting so two runs never build the same order.

**Confirm payment with Stripe before building a live order.** The order row alone isn't proof (it can be written
without paying). Fetch `https://launchwellco.com/api/order?session_id=<stripe_session_id>`: it re-checks the session
with Stripe. Build only if it returns `"paid": true` and `"test": false`. Otherwise set `status = 'unpaid'`, put the
response in `meta.payment_check`, don't build or email, and email hello@launchwellco.com with the order id.

## 3. Research first (before writing anything)

Use web search. Find and record in `research`:
- 2 to 4 demand signals with real https sources (official stats, reputable news, search or community evidence).
- 3 to 6 real competitors, free and paid, each with price, link and the gap it leaves.
- The gap, why it can sell, price reasoning against what people already pay, and 3+ risks with a plan for each.
If the research shows the chosen product can't compete, change the product's angle and features within the
buyer's studio choices (same title and topics) and say so in `research.price_reasoning`. Never invent a
source, a price or a statistic. Set `research.checked` to today's date.

## 3b. Founder truth

Only the buyer's quiz answers and studio notes are true about them. Never write a first-person result,
anecdote, customer story, testimonial, qualification or number they didn't give ("I saved", "I found",
"my deposit", "buyers always told me"). Where a post would be stronger with their own story, write it in a
way that's true without one and add `story_prompt` telling them what to swap in. Respect their camera answer
(faceless means hands, objects, screen recordings and voiceover only) and their weekly time.

## 3c. Write the build

Read `answers` (what the buyer told the quiz), `reveal.directions[studio.direction]` and `studio`
(name, tagline, look, template, product, topics in order, notes). Honour every studio choice exactly:
the name, look, template, product title and section order are the buyer's and are not changed.
Read `studio.notes` and act on anything reasonable in it.

Search the web before writing any fact that could have changed (government schemes, platform fees,
rules, prices). Never invent statistics, studies or quotes.

The finished example to match for shape, length and voice of everything except the product is
`tests/fixtures/build_example.json`. Read it before writing. The product itself is not written as JSON any more:
it is designed and built as its own file (section 3d). Build JSON shape (word limits are enforced by the validator):

```
name, tagline (<=9 words), look, template
product: {bespoke: true, title, subtitle (<=14), welcome (<=40), footer,
  screens[4 to 8]: {title, summary}}   NOT the product: a plain list of its parts and what the customer does in each,
  written after the file is built, for the build page and the website
blueprint: {
  summary (<=30), who: {line (<=30), details[3]}, why_you (<=28),
  problem: {before[3], after[3]}   short phrases
  ladder[3]: {name, price, when, what}   now, a few months in, later
  pillars[3]: {title, line, example}
  where[4 to 6]: short chips
  month_one[4 to 6]: short actions
  watch[3]: {metric, why}
  positioning (<=30): who it's for, what it does and how it differs from the free options, in one plain sentence
  why_pay (<=30): what the paid product does that the free options in `research` don't
  first_goal: {steps[3]: {sales, label}, note}   e.g. 5, 25, 50 sales. Goals, never forecasts or income figures
}
brand: {words[3], say[3] (lines in their voice), avoid[3], bio (<=22)}
research: {checked, demand[2-4]: {stat, signal, source, url}, competitors[3-6]: {name, type Free|Paid, price, url, what, gap},
  gap, why_it_can_sell, price_reasoning, risks[3+]: {risk, plan}}
content_strategy: {weeks[5]: {week, focus}, mix_note, filming[4]: {week, minutes, clips[]: {id, name, film, days[]}}}
  Week focus runs: problem, trust, solution, objections and purchase, then repeat what worked. Every week still mixes objectives.
content_plan[30]: {day 1..30, objective Discovery|Authority|Bridging|Conversion|Community (about 12/6/6/3/3),
  why (one line: the psychology), measure (what to watch), minutes (time to make), clip (filming guide id, for reels),
  timings[] (for reels, one per on_screen line, e.g. "0-3s"), story_prompt (optional), format Reel|Carousel|Story|Pin, pillar (one of the 3 pillar titles),
  hook (<=14, same as on_screen[0]; a scroll-stopper built on curiosity, a challenged assumption or a specific situation, not an article heading), on_screen[2 to 8] (text on screen: reel beats or carousel slides, <=12 words each),
  show (<=28: what to film or show, faceless unless the quiz says they're happy on camera), caption (<=120, ends with a CTA that fits the objective: save, comment, share, visit the profile or buy; never the same closing line more than 3 times),
  hashtags[5] (lowercase, niche to their audience, no generic tags like #love or #instagood)}
  Mix: roughly 12 reels, 10 carousels, 5 stories, 3 pins. Rotate the three pillars. Numbers in posts must match the product.
lead_magnet: {title, promise, why, product: {bespoke: true, title, screens[1 to 3]: {title, summary}}}   a free taster,
  built as its own small file in the same design as the product (section 3d). It must be genuinely useful alone and
  make the paid product the obvious next step. It is served at /p/<product_token>/free/.
emails: {setup[3-6]: {title, body}, pre[4-6], post[3-5]}, each email {when, trigger, subject, preview, body (<=150 words), cta}.
  pre: 1 delivers the free tool with {free link}, then introduce the buyer (true background only), the problem, the paid
  product with {planner link} (or {product link}), then objections and the honest refund line. post: delivery and first
  use, progress, the step people drop off at, then a feedback request. Signed with their first name.
sales: {headline (<=9), subheadline (<=16), intro (<=70), cta, bullets[4 to 6], who_for[3], faq[3 to 5]: {q, a}, price_aud,
  demo: {title, result, detail (<=30)}   one concrete example result the product produces with its default numbers
    (e.g. "March 2029" or "$44,500"), worded as an example, never a promise. For a product without a calculator,
    the result is the most useful thing it gives on first use ("A 10 minute routine for tonight's reader"), not a label
  after_purchase (<=40): exactly what happens the minute they pay (what arrives, where, what to tap first)
  access (<=30): devices it works on, one-off or subscription, how long they keep it
  listing (<=60): a short shop listing description for platforms with a small description box}
setup[6 to 10]: {title, body (<=40)}   ONE recommended route, every click spelled out (see below)
costs[4 to 8]: {item, cost, note}   what it costs them to run: selling platform, payment fees, email tool, hosting,
  optional domain. Check each price on the provider's own pricing page this run. costs_checked: "Month YYYY"
launch_plan[14]: {day, title, body (<=22)}
```

**The product must deliver what the sales page promises.** Every promise in `sales` and the posts needs something
in the product file that does it (section 4 checks this).

Sensitive topics (money, health, legal, children): general information only, no personalised advice,
official sources linked, never assume a value that changes the answer (leave it for them to enter with a
clear hint), and say what the result does and doesn't mean.

**How it should sound.** Read it aloud. If it sounds like a brochure or a chatbot, rewrite it.
- Write like the buyer talking to a friend over coffee: contractions, short sentences, real numbers, real
  nouns ("the hot water system that dies in week one", not "unexpected expenses").
- Use their actual experience from the quiz answers. "Ten years at the front desk" beats "industry expertise".
- One idea per line. If a line needs a comma and an "and" and another comma, split it.
- Never: "Here's", "Whether you're", "It's not X, it's Y", "not just", "unlock", "elevate", "seamless",
  "journey", "navigate", "empower", "game changer", "peace of mind", "take the guesswork out", "imagine",
  rhetorical questions as openers, lists of three adjectives, exclamation marks.
- Australian spelling. No en or em dashes. No income promises. Speak to the buyer as "you"; brand and sales
  copy is in the buyer's own voice.

**Free tool versus paid product.** The free tool gives one useful answer. The paid product does what the free one
can't: tracking over time, a plan, scenarios ("save $50 more a week and you get there 8 weeks sooner"), saved progress.
Say that difference in `why_pay`, the sales page and the emails. Never let the free tool give away the paid product's
main result in full.

**Selling it without help.** Write `setup` for someone who has never sold anything online. One recommended route
(the one that fits their budget, time and tech answers), not a menu of platforms. Each step names the exact page or
button ("In Stan, tap Store, then + Add Product, then Digital Product") only when you have confirmed it on the
provider's own help pages this run; otherwise describe what to look for ("find the option to add a digital product")
rather than guessing a button name. Check the free plan's limits against what the route needs (for example
automation steps) and say plainly if they'll need the paid plan. Include: the shop and payments, uploading
the product and PDFs, the email tool and its automations, a full test purchase with their own card, and the bio link.
One step must say plainly that the product is a web link anyone with the link can open, and suggest selling the PDF
editions through the shop's own delivery if that matters to them. Include a "Connect your payments" step for their route
(Stan and Payhip pay out through their own Stripe or PayPal account; Etsy handles payments itself), checked on the
provider's help pages this run. If `website` is true they bought the website: add a step to paste their product's checkout
link into the Website tab of their build page and put their website link (not the shop link) in their bio. The website itself
is made automatically from the build, so there is nothing extra to write for it. `costs` lists what this route costs, checked today.

**Emails.** Use three different placeholders and never mix them: {free link} (the free tool), {sales link} (the
sales page, in every pre-purchase email) and {product link} (the paid product, only in post-purchase emails, never
before purchase). Every email's `trigger` says exactly when it sends, counted from one event: "2 days after they
sign up" or "Straight after purchase", never "after email 2". `emails.setup` must include: tag buyers and stop
every pre-purchase email once someone buys; add the unsubscribe link and only email people who signed up. The
feedback request goes around 30 days after purchase, once they have had time to use it; earlier post emails check
progress.

**Launch timing.** One schedule across `blueprint.month_one`, `content_plan`, `setup` and `launch_plan`. Launch plan
order: days 1 to 2 test the product and ask two or three people in their audience to try it; days 2 to 4 shop, emails
and free tool; day 4 a full test purchase; day 5 profiles and bio link; day 6 film the first batch; day 7 launch;
days 8 to 14 authority, bridging, a direct offer, an objection answered, numbers reviewed, next test chosen. At least
one Conversion post sits in days 1 to 7 of `content_plan`.

**When sales are slow.** `research.price_reasoning` and `blueprint.watch` diagnose before they discount: few views
means work on hooks; views but no clicks means the bridging posts and bio; clicks but no sales means the sales page
and price. Only suggest a lower price once people are visiting the sales page and not buying.

**Hooks.** Each hook names a specific situation, number or belief their audience has, and gives a reason to keep
watching. Turn topic labels ("First home savings checklist") into hooks ("The five numbers to work out before your
first open home"). Use their real background in an authority hook in their words ("I spent ten years inside a real estate
agency"), never as a bare label.

**Higher-risk topics** (money, property, tax, health, legal, children, food safety): estimates are "estimated",
never "the month you'll get there"; say "selected" schemes, never "every"; describe pre-approval and similar as
conditional ("a conditional indication of what a lender may offer"); point to a licensed professional for advice;
link official sources. Quiz results must never state a fact the buyer's answers contradict: if a result's text says
they have something (pre-approval, a diagnosis, a licence), no combination of answers saying they don't may reach that
result. When two results tie, give the more cautious one. Play every combination of answers and check that every
result can be reached and none contradicts what was answered.

**Sums.** Guard every sum in the product so it can't go negative, divide by zero or show NaN. Try it at the example
numbers, at zero, at each input's limits and at very large numbers before you upload.
Give spending trackers a clear label: if they only cover everyday spending, say so in the title or summary
("Everyday spending"), and never treat money they could save as money they have committed to save.

**Every build should feel written for them alone.** Buyers compare builds and Launchwell posts them side by side as
before and afters, so stock phrasing shows. Don't open the blueprint summary with "A phone planner that", don't use
"Quick intro for anyone new" (or close variants) as a post, and don't end the price reasoning with the same "if it's
slow after 30 days, test A$X" line. Say each of those things in a way that comes from their niche and their answers.
No hook may be a question (that includes "Doing your own wedding flowers?"); turn it into a statement.

**Figures that change by date** (tax rates, thresholds, fees, grant amounts): label them with the period they apply to
("2026 to 27 rates") beside the figure, show when it was checked and link the official source,
and say in the product what changes next if a change is already legislated (for example the 1 July 2027 tax rate cut).

## 3d. Design and build the product (the part that matters most)

Every product is designed from scratch for this one business idea. There is no template, no engine and no fixed set
of screen types. Two products from two orders should look and work like they came from two different studios. If the
product could have been made for a different idea by swapping the words, start again.

Read both reference products first, all the way through, and open them at phone width:
`samples/bespoke/dinner-sorted.html` and `samples/bespoke/diy-wedding-flowers.html`. They are the standard. Do not copy
their layout, colours, fonts or structure into a build: they show the level, not the look.

**Start from what the customer is trying to get done**, not from screens. Write down, before any code:
1. The one job the customer opens this for, in their words ("know what's for dinner and what to buy").
2. What they should have in their hand after two minutes that they didn't have before (a list, a number, a plan, a date).
3. The two or three things they'll change, tick or come back to.
Then design the one main view that does the job, and only add a second or third view if the job needs it. A product
that does one job well beats six screens of reading. Honour the studio choices (name, product title, topics): every
topic must be covered by something the customer does, but topics are not screens.

**Make it specific.** Real items with real numbers for this niche (meals with ingredients and prices, flowers with
stem counts, sessions with times), researched this run where a fact could have changed. Sensible defaults filled in,
so it shows a useful result the moment it opens. Results that respond straight away when something changes. Something
to take away: a list to copy, a total, a date, a plan.

**Design it properly.** Choose type, colour and layout for this audience and this subject, as a designer would:
one display font and one text font from Google Fonts, a palette that fits the subject (taken from the studio look's
colours when they suit, never the same palette as the last build), generous spacing, large tap targets, one clear
primary action per view. Phone first at 390px wide, comfortable up to desktop. No horizontal scrolling. No walls of
text: a line or two, then something to tap. Respect `prefers-reduced-motion`. Buttons and inputs need labels a screen
reader can read, and text needs readable contrast.

**Photos.** Four to ten photos made for this product (the actual dishes, flowers, rooms, tools it talks about), each
one earning its place. Make each one through the site, using an upload ticket for this order (one ticket makes up
to 16 photos, so ask for the product ticket early and a second ticket if you need more):

```
curl -sS -X POST -H "Content-Type: application/json" -o photo1.jpg -w "%{http_code} %{content_type}\n" \
  -d '{"prompt": "<what is in the photo, the setting, the light, the angle>", "aspect": "4:3"}' \
  "https://launchwellco.com/api/photo?ticket=<ticket>"
```

A good answer is `200 image/jpeg` and the file is the photo. Aspects: 1:1, 4:3, 3:4, 3:2, 2:3, 16:9, 9:16, 4:5, 5:4.
Describe a real photograph (subject, surface, light, angle), keep one consistent style across the set, and look at
every photo before using it: throw out and remake any with odd hands, garbled text or the wrong subject. Never use a
remote image, a stock photo or a photo of a real person. Resize to 900px wide, JPEG quality about 74, and build each
one into the file as a data URI. If the route answers anything else twice in a row (for example `no_key`), stop, set
the order back to `studio_done`, and email hello@launchwellco.com with the answer: a build does not ship without its photos.

**One file, hers to keep.** The product is a single HTML file that works anywhere: opened from a phone's files, or on
any web host. That is the whole handover, so these rules are checked by `/api/upload` and nothing uploads until they pass:
- Starts with `<!doctype html>`, has the viewport meta tag and a `<title>`. Under 3 MB.
- All CSS and JavaScript inside the file. No external scripts, no remote images, no relative file paths. Only Google
  Fonts may load from outside, with system fonts as the fallback.
- It never sends or fetches anything: no `fetch`, `XMLHttpRequest`, `sendBeacon`, `WebSocket`, cookies or forms that post.
- Everything the customer enters is saved with `localStorage` under one key named for the product (in try/catch), so
  it's there when they come back.
- **Colours** are hex values set as variables in one `:root { }` block at the top of the first `<style>`, with plain
  names (`--background`, `--text`, `--accent`, `--card`). The buyer changes them in the editor.
- **Content** lives in exactly one `<script type="application/json" id="lw-content">` block that the page's script reads:
  every name, price, amount, step, option and photo, and every line the script writes to the page (totals wording,
  messages, button labels that change). Use named keys the buyer will understand, because the editor shows them as
  labels (`price_per_stem`, not `p`; objects with a `name`, not positional arrays). Keys that are wiring, not content,
  start with an underscore (`_aisle`) or are called `id`: the editor hides those. Photos in the data are data URIs.
- Wording that never changes can sit in the HTML as ordinary text: the editor lets the buyer change any text in the page.
- Nothing in it mentions Launchwell or any AI tool. No en or em dashes. Australian spelling.
- No sign-up, no login, no email capture inside the product.

Build the free tool the same way: a second, smaller file in the same design (same fonts and colours) that gives one
useful answer and stops there.

Check each file before uploading: `python3 -I scripts/validate_build.py --file product.html` until it prints OK.

## 4. Check (do not skip)

1. Run `python3 -I scripts/validate_build.py build.json` until it prints OK, and `--file` on both product files.
2. Claims against features: list every promise in `sales` and `content_plan` and point to the screen that
   delivers it. Fix the product or the claim for anything that has no screen behind it.
3. Numbers: every figure in posts and sales copy must match what the product calculates with its defaults.
4. Critique as a sceptical buyer, then as a marketer: would someone pay this price over the free options in
   `research`? Would the first five hooks stop a scroll? Rewrite the weakest three of each.
5. Use it: open each product file in a browser at 390px wide and at 1280px. Tap everything. Change every input to
   zero, to its limit and to something silly. Reload and confirm what you entered is still there. Take screenshots and
   look at them: no clipped text, no overlap, no sideways scroll, every photo loaded, nothing that reads NaN or undefined.
6. The side by side test: put a screenshot next to the two reference products and the last build delivered. If yours
   shares a layout with any of them, redesign it. If it looks less finished than the references, it isn't done.
7. The editor test: run `python3 -c "import sys;sys.path.insert(0,'.');from lib import custom;[print(f['group'],'|',f['label'],'|',str(f['value'])[:40]) for f in custom.fields(open('product.html').read())]"`
   and read the list as the buyer. Every price, name, amount and line she might want to change must be there with a
   label she'd understand. Fix the data's key names until it reads well.

## 4b. Last read

Save the JSON to a file and run `python3 -I scripts/validate_build.py build.json` until it prints OK.
Then read it through once as the buyer: does every screen deliver what its title promises?

## 5. Save and deliver

**Beta review hold.** While `select value from business_builder.config where key = 'review_builds'` returns `on`
(it does during the paid beta), a finished build is saved but NOT sent: run the update below with `status = 'review'`
instead of `'delivered'` (keep `delivered_at = now()` so the build page opens), skip the buyer email, and email
hello@launchwellco.com instead: subject "Build ready for review: <first name>", the build page link, and the one thing
you'd most want a person to check. Every run, also deliver approved builds:
`select id, first_name, email, access_token from business_builder.orders where status = 'approved';` For each, send the
buyer email below and set `status = 'delivered'`. Abbi approves a build by asking Claude to set its status to
`approved`. The 48-hour delivery promise still applies, so if a build has sat in review for 36 hours, email
hello@launchwellco.com again.

Upload the two product files first, then save the build JSON (the update below). For each file ask for a ticket
(`select business_builder.upload_ticket('<id>', 'product');` and again with `'free'`; a ticket lasts 45 minutes), then:

```
curl -sS -X PUT --data-binary @product.html "https://launchwellco.com/api/upload?ticket=<ticket>"
```

It answers `{"ok": true}` or a list of `problems` to fix. A build is not finished until both uploads return ok.
When the buyer email goes out (now, or when an approved build is delivered), stamp when the starter link ends:
`update business_builder.orders set meta = meta || jsonb_build_object('starter_until', now() + interval '60 days') where id = '<id>';`

```sql
update business_builder.orders set build = '<json>'::jsonb, status = 'delivered', delivered_at = now()
where id = '<id>';
```

Open `https://launchwellco.com/b/<access_token>`, `/p/<product_token>/` and `/p/<product_token>/free/` and confirm they load.
Email the buyer from `Launchwell <hello@launchwellco.com>`: subject "Your build is ready", their first
name, one line about what's inside, a big button to `https://launchwellco.com/b/<access_token>`, and
"Bookmark that page: it's yours to keep." Then three short lines: the product is one file that's theirs to download
and keep; the starter link on the build page lets them sell from today and stays live for 60 days; the build page has
the steps for putting the file on their own address. Reply-to hello@launchwellco.com.

If anything fails, set `status = 'studio_done'` back so the next run retries, and note the error in
`meta.build_error` and count tries in `meta.build_tries`. If an order has failed three times, email hello@launchwellco.com with the order id.

## 5a. Website check (every run)

The website (A$49) switches on as soon as Stripe sends the buyer back, so confirm it was really paid:

```sql
select id, access_token, stripe_session_id, website_session from business_builder.orders
where website and coalesce((meta->>'website_checked')::bool, false) = false;
```

For each, `GET https://launchwellco.com/api/member?f=website_confirm&t=<access_token>&s=<website_session>`. If it returns
`"paid": true`, set `meta = meta || '{"website_checked":true}'`. If not, set `website = false` and put the response in
`meta.website_check`, then email hello@launchwellco.com with the order id. Test sessions (`cs_test_`) are fine to mark checked.

## 5c. Starter link reminders (every run)

A bespoke build's starter link is live for 60 days. Buyers who haven't moved their product get three reminders.

```sql
select id, first_name, email, access_token, starter_until, reminder from business_builder.starter_reminders;
```

For each row send one email from `Launchwell <hello@launchwellco.com>`: subject "Your starter link ends in <reminder> days",
their first name, the date it ends, what to do (download the file from the build page, put it online with the steps
there, paste the new address into the build page so the old link forwards and customers who already have it still get
in), and a button to `https://launchwellco.com/b/<access_token>#product`. Plain and friendly, no pressure. Then:
`update business_builder.orders set meta = jsonb_set(meta, '{starter_reminded}', coalesce(meta->'starter_reminded', '[]'::jsonb) || to_jsonb(<reminder>)) where id = '<id>';`

## 5b. Change requests (every run)

```sql
select id, access_token, meta->'change_requests' as reqs, build from business_builder.orders
where delivered_at is not null and meta->'change_requests' @> '[{"status":"waiting"}]';
```

For each waiting request: make the change, then update everything connected so the build stays consistent.
They may have edited their build themselves in the editor (`meta.edited_at`). Always start from the current `build`, keep their own
wording, hidden sections (`hidden: true`), their own sections (`custom: true`), colours and logo (`product.colors`, `product.logo`,
`product.icon_192`, `product.icon_512`) unless the request is about them. Save through `bb_save_build` so the old version is kept
and they can undo it.
- name: brand, bio, logos (they redraw from `name`), sales copy, emails, content plan captions and on-screen text, product `brand`.
- price: `sales.price_aud`, blueprint ladder, research price reasoning, every caption, email and on-screen line that mentions it.
- look: `look` (one of the looks) and nothing else unless they ask.
- product: for a bespoke build (`build.product.bespoke`), download their current file first
  (`curl -sS -o product.html https://launchwellco.com/b/<access_token>/download`, or `/download-free`), because they may have
  edited it. Change that file, keep every edit they made, run the `--file` check, and upload it with a new ticket.
  Then update any sales bullets, posts and emails that describe what changed. For an older build: the screens they named.
- audience: blueprint, research, sales, content plan and emails. This is big; if it's really a new business, reply instead.
- content / other: do what they asked, within the build.
Run the validator and the claims check again, save `build`, set that request's `status` to `done` with `done_at`, and email them
from hello@launchwellco.com: what changed and the link to their build page. If a request can't be done (it's a whole new
business, or unlawful), set `status` to `declined` with a `reply`, and email them the reason.

## 6. Housekeeping (first run after midnight Melbourne time each day)

The privacy policy promises these, so do them:
- Delete quiz leads older than 12 months that never bought:
  `delete from business_builder.reveal_leads l where l.created_at < now() - interval '12 months' and not exists (select 1 from business_builder.orders o where o.lead_id = l.id);`
- Builds delivered more than 12 months ago: email the buyer a reminder to download their files 30 days before, then clear `build` (keep the order row for tax records) unless `meta.keep` is true.

## 7. Monthly member drops (every run)

Members pay A$27 a month. Each one gets one drop a month: an opportunity report for their niche, one new
product idea, and 30 new posts. Find who is due:

```sql
select q.*, (select max(created_at) from business_builder.member_drops d where d.order_id = q.order_id) as last_drop_at
from business_builder.member_queue q
where q.status in ('active', 'trialing')
  and (q.last_period is null or q.last_period < q.this_period)
  and coalesce((select max(created_at) from business_builder.member_drops d where d.order_id = q.order_id), 'epoch') < now() - interval '25 days'
limit 3;
```

For each, first confirm with Stripe through the site (it also refreshes the status):
`GET https://launchwellco.com/api/member?f=check&t=<access_token>` must return `"member": true` and a `status` of
`active` or `trialing`. If not, skip it. Skip test memberships (`livemode` false) unless this run was asked to make one.

Then read the order's `build` and every earlier drop (`select period, drop from business_builder.member_drops where order_id = '<order_id>'`).
Research this month for their niche with web search, the same way as section 3: real https sources only, never an
invented statistic, rate, date or quote. Write the drop to match `tests/fixtures/drop_example.json` for shape, length and voice:

```
report: {headline (<=14 words), summary (<=60), checked (today), signals[2-4] {stat, signal, source, url},
         opportunities[3] {title, why (<=40), move (<=30, one thing to post or do this month)},
         dates[2-6] {date, what, idea} for the weeks ahead (only dates you've confirmed)}
idea: {name, who, what (<=40), why_now (<=35), screens[4-8 titles], price_aud}   a product they could add next, not one they have
content_plan[30]: same post shape and rules as the build (section 3c), days 1 to 30, their pillars, new hooks only
content_strategy: {mix_note, weeks[4-5] {week, focus}}
```

The posts follow everything in 3b and 3c (founder truth, their camera answer, how it should sound). Bridging and
conversion posts point at screens their product actually has. Tie the month to what's happening: seasons, holidays,
news in their niche, and what the research found.

Check: save the drop and the parent build to files, save earlier drops as a JSON list of their `drop` objects, then run
`python3 -I scripts/validate_build.py --drop drop.json build.json earlier.json` until it prints OK. Then read it as the
member: would this be worth A$27 on its own? Rewrite the weakest opportunity and the five weakest hooks.

Save and deliver:

```sql
insert into business_builder.member_drops (order_id, period, drop, delivered_at)
values ('<order_id>', '<this_period>', '<json>'::jsonb, now());
```

Open `https://launchwellco.com/b/<access_token>#member` and confirm the month shows. Email the member from
`Launchwell <hello@launchwellco.com>`: subject "Your <Month> drop is here", first name, the report headline as one line,
the product idea name, "plus 30 new posts", and a button to `https://launchwellco.com/b/<access_token>#member`.

## 8. Extras (every run)

An extra is another product for the same business: same name and brand, its own file and its own starter link,
sales copy and 10 launch posts. A$79, or A$49 for members.

```sql
select * from business_builder.extras_queue where status = 'waiting' order by created_at limit 2;
```

Confirm payment first: `GET https://launchwellco.com/api/member?f=extra_confirm&t=<access_token>&s=<stripe_session_id>`
must return `"paid": true`. If not, set `status = 'unpaid'` and skip. Skip test extras (`livemode` false) unless asked.
Set `status = 'building'` before starting.

Read `brief` (what they asked for: `name`, `note`, and `period` if it came from a monthly idea, in which case read that
drop's `idea` too) and `parent_build`. Research the product the same way as section 3 (who already sells it, price,
the gap). Write:

```
product: {bespoke: true, title, subtitle, screens[4 to 8]: {title, summary}}   the list of its parts, as in section 3c.
  The product itself is its own file, designed and built exactly as section 3d says (photos, one file, every rule),
  in the same fonts and colours as the buyer's first product so the two sit together as one brand, with its own layout
sales: {headline (<=9 words), sub (<=16), bullets[4-6], description (<=90), price_aud}
posts[10]: launch posts, same post shape and rules, days 1 to 10, their pillars
```

If the request is a whole new business or unlawful, set `status = 'declined'`,
put the reason in `meta.reply`, refund it in Stripe (ask Abbi first), and email them.

Check: `python3 -I scripts/validate_build.py --extra extra.json build.json` and `--file product.html` until OK, then run
section 4 steps 2 and 5 to 7 on it. Upload the file before saving: `select business_builder.upload_ticket('<order_id>', 'x:<extra id>');`
then `curl -sS -X PUT --data-binary @product.html "https://launchwellco.com/api/upload?ticket=<ticket>"` until it answers ok.
Use `meta = meta || jsonb_build_object('starter_until', now() + interval '60 days')` in the update below.

```sql
update business_builder.extras set build = '<json>'::jsonb, status = 'delivered', delivered_at = now() where id = '<id>';
```

Open `https://launchwellco.com/p/<product_token>/` and `/b/<access_token>#member` and confirm both load. Email them:
subject "Your new product is ready", its name, the starter link (live for 60 days, with the file to download and
keep on their build page), and a button to their build page.
