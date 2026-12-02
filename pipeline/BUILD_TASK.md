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

Build JSON shape:

```json
{
  "name": "", "tagline": "", "look": "", "template": "",
  "product": {"title": "", "subtitle": "", "welcome": "", "footer": "", "screens": []},
  "blueprint": [{"title": "", "body": "markdown"}],
  "brand": {"voice": "markdown", "bio": "", "post_ideas": [""]},
  "sales": {"headline": "", "subheadline": "", "body": "markdown", "bullets": [""], "faq": [{"q": "", "a": ""}], "price_aud": 27},
  "setup": [{"title": "", "body": "markdown"}],
  "launch_plan": [{"day": 1, "title": "", "body": "markdown"}]
}
```

**Product screens**: one screen per studio topic, same order, same title, same type. Shapes
(see `tests/fixtures/interactive_sample.json`):
- lesson: `body` (markdown, 250 to 600 words of real teaching), optional `callouts` [{title, body}]
- checklist: `groups` [{title, items[]}], 10+ items
- quiz: `questions` [{q, options [{label, scores {key: n}}]}], `results` {key: {title, body}}; 5+ questions
- planner: `fields` [{label, type text|textarea|date|number|select, hint, options}], `repeatable`, `entry_label`
- tracker: `rows[]`, `periods`, `period_label`
- calculator: `inputs` [{id, label, unit, default, hint}], `outputs` [{label, formula, format currency|percent|number}], `note`.
  Formulas use input ids, numbers, + - * / ( ) and min max round ceil floor abs only.
- reference: `items` [{term, detail}], 8+ items
Every screen gets a `summary` (one short line). Content must be specific to this buyer's niche: someone
paying for it should learn or get something done on every screen.

**Blueprint** (6 to 8 sections): who it's for, the problem, the offer and price ladder (this product, a
next product, a bigger offer later), where buyers are found, the content angle, what to do in month one,
what to measure. **Brand**: voice notes, a ready bio under 150 characters, 12 post ideas.
**Sales**: a complete sales page. Start from the price in `reveal.directions[n].price.aud` unless the product has grown enough to justify more. **Setup**: step by step for selling it (Stan Store, Payhip or the
buyer's own site; hosting the product with the zip; delivering the link). **Launch plan**: 14 days, one
small job each.

Writing rules: Australian spelling. No en or em dashes. Plain, warm, specific, expert. No income
promises, no hype words. Write in the buyer's voice for brand and sales copy, and speak to the buyer as
"you" everywhere else.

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
