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

The finished example to match for shape, length and voice is `tests/fixtures/build_example.json`.
Read it before writing. Build JSON shape (word limits are enforced by the validator):

```
name, tagline (<=9 words), look, template
product: {title, subtitle (<=14), welcome (<=40), footer, screens[]}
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
lead_magnet: {title, promise, why, product}   a free 1 to 3 screen taster built with the same engine (usually a light
  version of the product's most useful calculator or checklist). It must be genuinely useful alone and make the paid
  product the obvious next step. It is served at /p/<product_token>/free/.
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

**Product logic must deliver what the sales page promises.** Connect the screens: calculator outputs and
inputs can `key` a value to share and inputs can take `from` another key (with `from_label`); planner fields can
`key` their latest value; `spending` screens (`categories`, `weeks`, `publish`, `result_label`) log real dollar
amounts and publish what could be saved each week. Add a home `dashboard` [{key, label, format, note}] of the
2 to 4 numbers that matter. Quiz options can `rule_out` results that aren't safe to give (e.g. no "ready"
without pre-approval) and results can have `next`. Reference screens get `verified` (month and year) and each
factual item a `source` {label, url} from an official site.

Sensitive topics (money, health, legal, children): general information only, no personalised advice,
official sources linked, never assume a value that changes the answer (leave it for them to enter with a
clear hint), and say what the result does and doesn't mean.

**Product screens**: one screen per studio topic, same order, same title, same type. Make every screen
something to do or tap, not something to read:
- lesson: `cards` [{title, body (<=35 words), big (optional number or short stat), points[] (optional), tone dark|accent (optional)}],
  4 to 7 cards, swiped one at a time. Or `steps` [{title, body}]. A `body` is only for one short line.
- checklist: `groups` [{title, items[]}], 10+ items, each a short action
- quiz: `questions` [{q, options [{label, scores {key: n}}]}], `results` {key: {title, body}}; 4 to 6 questions
- planner: `fields` [{label, type text|textarea|date|number|select, hint, options}], `repeatable`, `entry_label`
- tracker: `rows[]`, `periods`, `period_label`
- calculator: `inputs` [{id, label, unit, default, hint, min, max, step}] (give min and max for sliders),
  `outputs` [{label, formula, format currency|percent|number|weeks|date_weeks, hero}]. Mark the one result
  people care about `hero: true` (it sits big at the top and moves as they drag). Add
  `progress` {label, value, goal} when there is a goal. Formulas use input ids, numbers, + - * / ( ) and
  min max round ceil floor abs only.
- reference: `items` [{term, detail (<=40 words)}], 6+ items
Every screen gets a `summary` (one short line). Content must be specific to this buyer's niche.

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
they have something (pre-approval, a diagnosis, a licence), every option saying they don't must `rule_out` that
result. List `results` from most cautious to most advanced: ties go to the first one listed. The validator plays
every combination of answers and checks every result can be reached.

**Calculators.** Guard every formula so it can't go negative or divide by zero (`max(0, ...)`, `max(1, ...)`). The
validator runs each output at the example numbers, at zero, at each input's limits and at very large numbers.
Give spending trackers a clear label: if they only cover everyday spending, say so in the title or summary
("Everyday spending"), and never treat money they could save as money they have committed to save.

**Every build should feel written for them alone.** Buyers compare builds and Launchwell posts them side by side as
before and afters, so stock phrasing shows. Don't open the blueprint summary with "A phone planner that", don't use
"Quick intro for anyone new" (or close variants) as a post, and don't end the price reasoning with the same "if it's
slow after 30 days, test A$X" line. Say each of those things in a way that comes from their niche and their answers.
No hook may be a question (that includes "Doing your own wedding flowers?"); turn it into a statement.

**Figures that change by date** (tax rates, thresholds, fees, grant amounts): label them with the period they apply to
("2026 to 27 rates") in the screen's `summary` or the input `hint`, add `verified` and a `source` from the official site,
and say in the screen what changes next if a change is already legislated (for example the 1 July 2027 tax rate cut).

## 4. Check (do not skip)

1. Run `python3 -I scripts/validate_build.py build.json` until it prints OK.
2. Claims against features: list every promise in `sales` and `content_plan` and point to the screen that
   delivers it. Fix the product or the claim for anything that has no screen behind it.
3. Numbers: every figure in posts and sales copy must match what the product calculates with its defaults.
4. Critique as a sceptical buyer, then as a marketer: would someone pay this price over the free options in
   `research`? Would the first five hooks stop a scroll? Rewrite the weakest three of each.
5. Render it: run the product with `engine/interactive.py` and open it at phone width; tap every screen.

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

```sql
update business_builder.orders set build = '<json>'::jsonb, status = 'delivered', delivered_at = now()
where id = '<id>';
```

Open `https://launchwellco.com/b/<access_token>`, `/p/<product_token>/` and `/p/<product_token>/free/` and confirm they load.
Email the buyer from `Launchwell <hello@launchwellco.com>`: subject "Your build is ready", their first
name, one line about what's inside, a big button to `https://launchwellco.com/b/<access_token>`, and
"Bookmark that page: it's yours to keep." Reply-to hello@launchwellco.com.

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
- product: the screens they named, plus any sales bullets, posts and emails that describe them.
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

An extra is another product for the same business: same name, look and template, its own quick start link,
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
product: same shape and rules as the build's product (section 3c), 4 to 8 screens, connected logic, sources on facts
sales: {headline (<=9 words), sub (<=16), bullets[4-6], description (<=90), price_aud}
posts[10]: launch posts, same post shape and rules, days 1 to 10, their pillars
```

If the request is a whole new business, unlawful, or something the engine can't make, set `status = 'declined'`,
put the reason in `meta.reply`, refund it in Stripe (ask Abbi first), and email them.

Check: `python3 -I scripts/validate_build.py --extra extra.json build.json` until OK, then run the claims check
(section 4, step 2) and render the product at phone width.

```sql
update business_builder.extras set build = '<json>'::jsonb, status = 'delivered', delivered_at = now() where id = '<id>';
```

Open `https://launchwellco.com/p/<product_token>/` and `/b/<access_token>#member` and confirm both load. Email them:
subject "Your new product is ready", its name, the quick start link, and a button to their build page.
