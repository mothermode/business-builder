# Test run 02: first real API run (Sophie, puppy niche)

Date: 29 November 2026. Ran on Vercel (production deployment), driven from /lab.

## Cost and time (OpenAI usage as reported per call; prices from OpenAI's published rates)

| # | Stage | Model | Input | Output (reasoning) | Searches | Seconds | US$ |
|---|---|---|---|---|---|---|---|
| 1 | research | gpt-6.1-terra | 49,010 | 3,003 (818) | 6 | 48.9 | 0.1240 |
| 2 | blueprint | gpt-6.1-terra | 3,726 | 4,232 (224) | 0 | 48.4 | 0.0249 |
| 3 | architecture | gpt-6.1-terra | 2,459 | 3,074 (185) | 0 | 37.2 | 0.0178 |
| 4 | content 1/5 | gpt-6.1-terra | 4,531 | 1,147 (0) | 0 | 13.6 | 0.0103 |
| 5 | content 2/5 | gpt-6.1-terra | 4,596 | 1,221 (0) | 0 | 15.2 | 0.0107 |
| 6 | content 3/5 | gpt-6.1-terra | 4,595 | 1,188 (33) | 0 | 13.9 | 0.0105 |
| 7 | content 4/5 | gpt-6.1-terra | 4,623 | 1,302 (0) | 0 | 15.3 | 0.0111 |
| 8 | content 5/5 | gpt-6.1-terra | 4,487 | 580 (0) | 0 | 7.4 | 0.0074 |
| 9 | review | gpt-6.1-sol | 6,007 | 1,329 (158) | 0 | 22.4 | 0.0253 |
| 10 | fix pages 8,5,4,15,3 | gpt-6.1-terra | 2,994 | 1,618 (193) | 0 | 18.8 | 0.0111 |
| 11 | fix pages 10,16 | gpt-6.1-terra | 1,867 | 635 (44) | 0 | 7.9 | 0.0050 |
| 12 | review 2 | gpt-6.1-sol | 6,282 | 968 (155) | 0 | 15.7 | 0.0222 |

Total: US$0.28, 12 calls, 0 retries, 0 trims needed, about 4.5 minutes of generation plus about 30 seconds of rendering.
Web search fee is an estimate (US$0.01 per call). Confirm against the OpenAI usage dashboard.

## Output
- Blueprint: 10 pages. Product: "The First Weeks Puppy Planner", 22 pages, A$9.90.
- Independent review (second pass): 84/100, not publication-ready. Two high issues remain (transport and emergency pages need an authoritative source added).
- No layout overflow. No engine warnings.

## What worked
- Research found real competitors with prices (Etsy AU$9.75 planner, Urban Pet Care US$9.99, Etsy body language guide AU$21.15) and used Australian sources, including Brisbane council registration.
- Safety: the transport page now says restrained or secured carrier, never unattended. The reviewer caught remaining gaps on its own.
- Every stage fits easily inside Vercel's 300-second limit. PDF rendering works on Vercel via Chromium.

## What did not
- Content is thin. About 230 output tokens per page. Pages are mostly form fields with little teaching. Weaker than the hand-written Test 01 guide.
- Over-cautious tone: "check with your vet" on nearly every page.
- Low price and planner format: architecture copied the cheapest competitors rather than positioning above them.
- Blueprint tells the customer to "build these pages in Canva", which contradicts the offer (the membership makes the product).
- Example rows use invented names (Sam, Alex).

## Prompt changes for run 03
1. Content: minimum words per page type; teaching pages must explain why and how with specific examples; reasoning effort medium.
2. Content: one professional-help line per page at most, unless it is a safety page.
3. Architecture: position against competitors on depth and usefulness, not on price; target the mid to premium band found in research.
4. Blueprint: the membership has already made the product, listing copy and launch assets; never tell the customer to create them.
5. Review: add a "thin content" check with a minimum teaching standard.
