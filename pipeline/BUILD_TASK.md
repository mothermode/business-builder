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
select id, first_name, email, access_token, livemode, answers, reveal, studio, meta
from business_builder.build_queue
where status = 'studio_done' order by studio_done_at limit 3;
```

Skip test orders (`livemode` false) unless this run was asked to build one. Mark each one `status = 'building'` before starting so two runs never build the same order.

## 3. Write the build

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
}
brand: {words[3], say[3] (lines in her voice), avoid[3], bio (<=22)}
content_plan[30]: {day 1..30, format Reel|Carousel|Story|Pin, pillar (one of the 3 pillar titles),
  hook (<=10, same as on_screen[0]), on_screen[2 to 8] (text on screen: reel beats or carousel slides, <=12 words each),
  show (<=28: what to film or show, faceless unless the quiz says she's happy on camera), caption (<=120, ends with a soft CTA),
  hashtags[5] (lowercase, niche to her audience, no generic tags like #love or #instagood)}
  Mix: roughly 12 reels, 10 carousels, 5 stories, 3 pins. Rotate the three pillars. Numbers in posts must match the product.
emails[3]: {subject, preview, body}   welcome emails for her buyers, sent day 0, 2 and 5, signed with her first name
sales: {headline (<=9), subheadline (<=16), intro (<=70), cta, bullets[4 to 6], who_for[3], faq[3 to 5]: {q, a}, price_aud}
setup[4 to 6]: {title, body (<=40)}
launch_plan[14]: {day, title, body (<=22)}
```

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
- Use her actual experience from the quiz answers. "Ten years at the front desk" beats "industry expertise".
- One idea per line. If a line needs a comma and an "and" and another comma, split it.
- Never: "Here's", "Whether you're", "It's not X, it's Y", "not just", "unlock", "elevate", "seamless",
  "journey", "navigate", "empower", "game changer", "peace of mind", "take the guesswork out", "imagine",
  rhetorical questions as openers, lists of three adjectives, exclamation marks.
- Australian spelling. No en or em dashes. No income promises. Speak to the buyer as "you"; brand and sales
  copy is in the buyer's own voice.

## 4. Check

Save the JSON to a file and run `python3 -I scripts/validate_build.py build.json` until it prints OK.
Then read it through once as the buyer: does every screen deliver what its title promises?

## 5. Save and deliver

```sql
update business_builder.orders set build = '<json>'::jsonb, status = 'delivered', delivered_at = now()
where id = '<id>';
```

Open `https://launchwellco.com/b/<access_token>` and `/b/<access_token>/app/` and confirm both load.
Email the buyer from `Launchwell <hello@launchwellco.com>`: subject "Your build is ready", their first
name, one line about what's inside, a big button to `https://launchwellco.com/b/<access_token>`, and
"Bookmark that page: it's yours to keep." Reply-to hello@launchwellco.com.

If anything fails, set `status = 'studio_done'` back so the next run retries, and note the error in
`meta.build_error` and count tries in `meta.build_tries`. If an order has failed three times, email hello@launchwellco.com with the order id.
