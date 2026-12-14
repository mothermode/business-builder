// Email templates for lw-emails. Plain functions so they can be previewed locally.
const SITE = "https://launchwellco.com";
let IMG = SITE;
export const setImageBase = (u: string) => { IMG = u; };
export const FN = `${Deno.env.get("SUPABASE_URL") ?? "https://goijnhetzacyypvgsrko.supabase.co"}/functions/v1/lw-emails`;
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" } as Record<string, string>)[c]);
const p = (t: string) => `<p style="margin:0 0 14px">${t}</p>`;
const h = (t: string) => `<h2 style="font-family:'Gilda Display',Georgia,serif;font-weight:normal;font-size:22px;line-height:1.25;margin:28px 0 8px;color:#2b2b2b">${t}</h2>`;
const btn = (href: string, label: string) => `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:24px 0 6px"><tr><td style="background:#1f3a8a;border-radius:99px"><a href="${href}" style="display:inline-block;padding:14px 26px;color:#faf4e8;text-decoration:none;font-size:16px">${esc(label)}</a></td></tr></table>`;

// Founding round phase: before (opens 14 Dec), open (founding spots on sale), full (closed, waiting for 1 Jan), all (open to everyone).
export type Phase = "before" | "open" | "full" | "all";
const WAIT: Record<string, string> = {
  before: "<strong>Founding builds open Monday 14 December at 9am (AEDT).</strong> There are only 10, and the link comes to your inbox the moment they open.",
  full: "<strong>The founding round is full.</strong> Builds open to everyone on 1 January, and you'll hear first.",
};

function shell(o: { pre: string; kick: string; title: string; body: string; unsub: string }) {
  // Letter style: white page, soft dark text, no header block, so it reads like an email from a person.
  return `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"></head>
<body style="margin:0;background:#ffffff;font-family:Helvetica,Arial,sans-serif;color:#2b2b2b">
<div style="display:none;max-height:0;overflow:hidden">${esc(o.pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff"><tr><td align="center" style="padding:30px 18px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px">
<tr><td style="padding:0 0 26px"><table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:#efe6d2;border-radius:99px 0 0 99px;padding:7px 8px 7px 16px;font-family:'Gilda Display',Georgia,serif;font-size:18px;color:#1f3a8a">Launchwell</td><td style="background:#efe6d2;border-radius:0 99px 99px 0;padding:5px 6px 5px 0"><div style="width:26px;height:26px;border-radius:99px;background:#1f3a8a;color:#efe6d2;font-size:15px;line-height:26px;text-align:center">&#8599;</div></td></tr></table></td></tr>
<tr><td style="font-size:16px;line-height:1.65">
  <h1 style="font-family:'Gilda Display',Georgia,serif;font-weight:normal;font-size:30px;line-height:1.2;margin:0 0 20px;color:#2b2b2b">${o.title}</h1>
  ${o.body}
</td></tr>
<tr><td style="padding:34px 0 0;font-size:12px;line-height:1.6;color:#8a8580;border-top:1px solid #eeeae4">
  Launchwell · <a href="${SITE}" style="color:#8a8580">launchwellco.com</a> · Questions? Just reply to this email.<br>
  Launchwell provides business education and tools and makes no promise of income or results.<br>
  <a href="${o.unsub}" style="color:#8a8580">Unsubscribe</a>
</td></tr></table></td></tr></table></body></html>`;
}

type Dir = { angle?: string; business?: { name_idea?: string; one_line?: string; niche?: string }; first_product?: { title?: string }; price?: { aud?: number }; fit?: { overall?: number } };

function card(d: Dir) {
  return `<div style="margin:0 0 14px;padding:20px 22px;border-radius:18px;background:#f6f4f1">
    ${d.angle ? `<div style="font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#8a8580">${esc(d.angle)}</div>` : ""}
    <div style="font-family:'Gilda Display',Georgia,serif;font-size:24px;line-height:1.2;margin:6px 0 6px">${esc(d.business?.name_idea)}</div>
    <div style="margin:0 0 10px">${esc(d.business?.one_line)}</div>
    <div style="font-size:14px;color:#6b6661">First product: ${esc(d.first_product?.title)}${d.price?.aud ? ` · $${esc(d.price.aud)}` : ""}${d.fit?.overall ? ` · Fit ${esc(d.fit.overall)}` : ""}</div>
  </div>`;
}

export function email(step: number, lead: { id: string; first_name: string; reveal: any }, phase: Phase = "before", spotsLeft = 10) {
  const buildsOpen = phase === "open" || phase === "all";
  const r = lead.reveal || {};
  const dirs: Dir[] = Array.isArray(r.directions) && r.directions.length ? r.directions.slice(0, 3) : [r];
  const top = dirs[0] || {};
  const name = (lead.first_name || "").trim();
  const open = (t: string) => (name ? `${esc(name)}, ${t}` : t.charAt(0).toUpperCase() + t.slice(1));
  const buy = `${SITE}/checkout?lead=${lead.id}`;
  const SAMPLE = `${SITE}/sample`;
  const founding = phase === "open" ? p(`<strong>Founding round: ${spotsLeft} of 10 builds left.</strong> Closes Sunday 20 December, or sooner if they go.`) : "";
  const cta = buildsOpen ? founding + btn(buy, phase === "open" ? "Claim a founding build for $149" : "Build it for $149")
    : btn(SAMPLE, "See a full sample build") + p(WAIT[phase] || WAIT.before);
  const unsub = `${FN}?u=${lead.id}`;
  const biz = top.business?.name_idea || "your business";
  const product = top.first_product?.title || "your first product";
  let m: { subject: string; pre: string; kick: string; title: string; body: string };
  if (step === 0) {
    const n = dirs.length;
    m = {
      subject: `${name ? name + ", your" : "Your"} ${n > 1 ? "three business directions" : "business direction"}`,
      pre: n > 1 ? "Three directions built from your answers, side by side." : "Your business direction, built from your answers.",
      kick: "Your free reveal",
      title: n > 1 ? "Three directions, <em>made for you</em>." : "Your direction, <em>made for you</em>.",
      body: [
        r.summary ? p(open(esc(r.summary).replace(/^Your/, "your"))) : p(open("here is your reveal.")),
        dirs.map(card).join(""),
        p("Pick the one that feels most like you. In your build studio you choose your name, your look, your product and the topics it covers, from options made for your answers. Then the whole business is built and checked, ready to launch."),
        buildsOpen ? cta : btn(SAMPLE, "See a full sample build") + p((WAIT[phase] || WAIT.before) + " Keep this email: your reveal is all here when you're ready."),
      ].join(""),
    };
  } else if (step === 1) {
    m = {
      subject: `What ${biz} looks like finished`,
      pre: "Every piece you need to launch, personalised to you.",
      kick: "The build",
      title: `${esc(biz)}, <em>finished</em>.`,
      body: [
        p(open(`here is what a build for ${esc(biz)} would include. Every piece comes from your reveal answers and the choices you make in the studio.`)),
        h("Your first product"),
        p(`${esc(product)}, made as an interactive product buyers use on their phones, plus print and phone PDF editions.`),
        h("The business behind it"),
        p(`A blueprint backed by real market research${top.business?.niche ? ` for ${esc(top.business.niche.charAt(0).toLowerCase() + top.business.niche.slice(1))}` : ""}, and a brand kit with name options, colours, fonts and the voice your business speaks in.`),
        h("The launch"),
        p("Sales copy ready to paste, setup steps for Stan, Payhip or Etsy, a 14-day launch plan, 30 days of posts with text on screen, captions and hashtags, plus a free taster tool and the emails that turn followers into buyers."),
        cta,
      ].join(""),
    };
  } else if (step === 2) {
    m = {
      subject: "The small decisions between an idea and a first sale",
      pre: "What to call it, what to charge, where to sell it, what to post first.",
      kick: "Why ideas stall",
      title: "Small decisions, <em>made</em>.",
      body: [
        p(open("most first products stall on small decisions. What to call it. What to charge. Where to sell it. What to post on day one.")),
        p("Each one is easy on its own. Stacked together, they keep a good idea sitting in the Notes app for months."),
        p(`Your build comes with an answer to each one for ${esc(biz)}, with the reasoning shown so you can check it and change it. The price comes from what similar products sell for right now. The setup steps are written for someone who has never sold online. The first 30 days of posts are ready to go.`),
        cta,
      ].join(""),
    };
  } else {
    m = {
      subject: buildsOpen ? "Last email about your reveal" : "Everything in a build, in one place",
      pre: "One payment, everything yours to keep.",
      kick: buildsOpen ? "Last one about this" : "The whole build",
      title: "Yours to <em>keep</em>.",
      body: [
        p(open(buildsOpen ? "this is the last email about your reveal, so here is everything in one place." : "here is everything a build includes, in one place, so it's ready when builds open.")),
        h("$149, once"),
        p("Your blueprint, brand kit, first product, sales copy, setup steps, launch plan, 30-day content plan, free taster tool and emails."),
        h("Everything is yours"),
        p("Keep it, sell it, change it. Your product lives on your own link, with no Launchwell branding on anything you sell."),
        h("Made for you"),
        p("Every build is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply." + (buildsOpen ? " This link keeps your reveal answers, so the build starts from them." : "")),
        cta,
      ].join(""),
    };
  }
  const html = shell({ pre: m.pre, kick: m.kick, title: m.title, body: m.body, unsub });
  const text = `${m.body.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim()}${buildsOpen ? `\n\nBuild it: ${buy}` : `\n\nSee a full sample build: ${SAMPLE}`}\n\nUnsubscribe: ${unsub}`;
  return { subject: m.subject, html, text, unsub };
}

// Founding round emails, sent once each to everyone on the reveal list who hasn't bought.
// Warm and show-don't-tell: every email has a real before and after from a sample build and says what Claude does.
// kind: f_soon (Fri 11 Dec 9am), f_open (Mon 14 Dec 9am), f_sample (Tue 15 Dec 7:30pm), f_worries (Thu 17 Dec 7:30pm),
// f_last (Sat 19 Dec 9am), f_final (Sun 20 Dec 6pm), f_jan (Fri 1 Jan 9am, builds open to everyone). Times AEDT. Pictures live in public/assets/email.
const inc = (items: string[]) => `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 16px">${items.map((t) =>
  `<tr><td style="vertical-align:top;padding:4px 10px 4px 0;color:#b89a5e">&#10003;</td><td style="padding:4px 0">${t}</td></tr>`).join("")}</table>`;
const steps = (items: string[]) => `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 16px">${items.map((t, i) =>
  `<tr><td style="vertical-align:top;padding:6px 12px 6px 0"><div style="width:28px;height:28px;border-radius:99px;background:#efe6d2;color:#1f3a8a;font-size:14px;line-height:28px;text-align:center">${i + 1}</div></td><td style="padding:8px 0">${t}</td></tr>`).join("")}</table>`;
const pic = (id: string, alt: string) => `<a href="${SITE}/sample" style="display:block;margin:8px 0 18px"><img src="${IMG}/assets/email/ba-${id}.png" width="516" alt="${esc(alt)}" style="display:block;width:100%;max-width:516px;height:auto;border:0;border-radius:18px"></a>`;
const closer = (t: string) => `<p style="margin:22px 0 0;font-style:italic;color:#6b6661">${t}</p>`;
const CLAUDE = inc(["Checks there's real demand for your business idea, with sources you can click",
  "Looks at what's already out there, what it costs and the gap it leaves",
  "Names it and gives it a brand: colours, fonts and a voice",
  "Builds your digital product to use on a phone, plus print and phone PDF versions",
  "Writes your sales page, setup steps and the emails that turn followers into buyers",
  "Plans 30 days of posts, with the text on screen, captions and hashtags"]);

export function foundingEmail(kind: string, lead: { id: string; first_name: string; reveal: any }, spotsLeft = 10) {
  const name = (lead.first_name || "").trim();
  const hi = name ? `Hi ${esc(name)},` : "Hi there,";
  const r = lead.reveal || {};
  const dirs: Dir[] = Array.isArray(r.directions) && r.directions.length ? r.directions : [r];
  const biz = dirs[0]?.business?.name_idea || "";
  const yours = biz ? esc(biz) : "your business idea";
  const buy = `${SITE}/checkout?lead=${lead.id}`;
  const SAMPLE = `${SITE}/sample`;
  const unsub = `${FN}?u=${lead.id}`;
  const left = spotsLeft > 0 ? p(`<strong>${spotsLeft} of 10 founding builds left.</strong> The round closes Sunday 20 December at 11:59pm (AEDT), or sooner if they go.`) : "";
  const claim = (label = "Claim a founding build for $149") => btn(buy, label);
  let m: { subject: string; pre: string; kick: string; title: string; body: string };
  if (kind === "f_soon") {
    m = {
      subject: "Founding builds open Monday",
      pre: "Ten builds from Monday 9am, and a look at what one turns into.",
      kick: "Founding round",
      title: "Your business idea, <em>finished</em>.",
      body: [
        p(`${hi} you did the free reveal, so you're the first to hear this.`),
        p("On Monday at 9am (AEDT), ten founding builds open. A build takes a business idea from your reveal and Claude turns it into a finished digital product, with everything around it, ready to sell. Here's one made for a made-up market stall holder:"),
        pic("market", "Before: a Notes app note about market stall money. After: The Market Stall Money Tracker, showing $445 profit."),
        p("Her note was one line: never know if I made a profit. The finished product works it out for her. Sales in, stall fee and stock out, and the real profit for the day."),
        h("What Claude does in a build"),
        CLAUDE,
        p("All of that is $149. There are ten founding builds, then they close until 1 January."),
        btn(SAMPLE, "Look through a full sample build"),
        p("Over the weekend, have another look at your three directions and pick the one you'd love to see finished. The link comes to this inbox at 9am Monday."),
        closer("Worst case, it's a very good weekend daydream."),
      ].join(""),
    };
  } else if (kind === "f_open") {
    m = {
      subject: "Founding builds are open",
      pre: `Ten builds at $149. Yours starts from ${biz || "your reveal"}.`,
      kick: "Open now",
      title: "Founding builds are <em>open</em>.",
      body: [
        p(`${hi} the founding round is open. This link keeps your reveal answers, so Claude starts from ${yours}.`),
        claim(),
        left,
        pic("dinner", "Before: a Notes app note about meal planning. After: The Dinner Decider, a weekly dinner planner."),
        h("How it works"),
        steps(["Claim your build for $149.", "Choose your direction, name, look and digital product in the build studio, from options made for your answers.",
          "Claude researches, builds and checks the whole thing. It's usually with you within 48 hours, and you can change the words and colours yourself after."]),
        h("What you get"),
        CLAUDE,
        claim("Start my build"),
        p(`<span style="font-size:14px;color:#8a8580">Every build is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.</span>`),
        closer("Your Notes app has done its job. It can rest now."),
      ].join(""),
    };
  } else if (kind === "f_sample") {
    m = {
      subject: "What Claude did with one line in a Notes app",
      pre: "A made-up business, start to finish, with everything Claude did along the way.",
      kick: "One build, start to finish",
      title: "From one note to <em>First Home, Sorted</em>.",
      body: [
        p(`${hi} here's a build from start to finish, so you can see exactly what you'd get. The business is made up. Everything Claude did for it is real.`),
        p("She'd spent ten years in a real estate office, and people kept asking her the same thing: how much do you actually need to save for a first home? That question was sitting in her Notes app."),
        pic("firsthome", "Before: a Notes app note about first home savings. After: The First Home Deposit Planner, showing a target date of December 2028."),
        h("What Claude did"),
        inc(["<strong>Checked the demand.</strong> 1 in 2 first home buyers in 2025 to 26 used the 5% Deposit Scheme or Help to Buy, up from 1 in 3 the year before.",
          "<strong>Looked at what's out there.</strong> Free bank calculators, Moneysmart and a bank's first home coach all give a one-off answer. None of them track your saving week to week, so that's the gap.",
          "<strong>Named it and gave it a voice.</strong> First Home, Sorted: calm, straight up, and from the agency side.",
          "<strong>Built the product.</strong> An eight-step planner: the real number (deposit plus stamp duty, fees and a buffer), four weeks of spending, a weekly amount, grants and schemes, and a target month that updates as you save.",
          "<strong>Did the business side.</strong> Running costs, sales page copy, setup steps, launch emails and 30 days of posts."]),
        btn(SAMPLE, "Look through the whole sample build"),
        p(`Yours would start from ${yours}, or whichever of your three directions you pick.`),
        claim(),
        left,
        closer("Everyone has a question their friends keep asking them."),
      ].join(""),
    };
  } else if (kind === "f_worries") {
    m = {
      subject: "Keen, but not quite sure?",
      pre: "The three questions people ask most before they claim a build.",
      kick: "Your questions",
      title: "Keen, but <em>not quite sure</em>?",
      body: [
        p(`${hi} if part of you wants to do this and part of you isn't sure, it's usually one of these three questions.`),
        h("What if it's the wrong business idea?"),
        p("Your reveal gave you three directions matched to what you know. In the build studio you pick one and choose its name, look and digital product, and Claude shows its reasoning for each option so you can decide."),
        h("I'm not techy. Can I actually do this?"),
        p("Everything arrives finished. The setup steps are written for someone who has never sold online. The main thing you connect yourself is your payments, and there's a step-by-step guide for that too."),
        h("What if I don't love it?"),
        p("You make the choices before it's built. Once it arrives you can change the words and colours yourself, and every build is checked before it goes out."),
        pic("plants", "Before: a Notes app note that says my plants keep dying. After: The Happy Houseplant Kit."),
        p("That one started as “my plants keep dying”. Now it's a plant care kit with a light quiz, a watering tracker and a list of pet-safe plants."),
        claim(),
        left,
        p("Got a different question? Just hit reply. Every reply gets read."),
        closer("Not sure is allowed. It's also very answerable."),
      ].join(""),
    };
  } else if (kind === "f_last") {
    m = {
      subject: spotsLeft > 0 ? `${spotsLeft} founding ${spotsLeft === 1 ? "build" : "builds"} left` : "The founding round closes tomorrow",
      pre: "The founding round closes Sunday night, then builds are closed until January.",
      kick: "This weekend",
      title: "Closes <em>Sunday night</em>.",
      body: [
        p(`${hi} if ${yours} has been on your mind since your reveal, this is the weekend to go for it.`),
        p("The founding round closes Sunday 20 December at 11:59pm (AEDT). After that, builds don't open again until 1 January."),
        spotsLeft > 0 ? p(`<strong>${spotsLeft} of 10 left.</strong>`) : "",
        claim(),
        pic("wedding", "Before: a Notes app note about a wedding budget spreadsheet. After: The Wedding Budget Planner, showing $23,000 left to spend."),
        p("This one started as a wedding budget spreadsheet idea. Now it tells a couple what's left to spend as they book, plus a twelve-month checklist."),
        h("What Claude does in your build"),
        CLAUDE,
        claim("Start my build"),
        closer("Imagine starting January with it already done."),
      ].join(""),
    };
  } else if (kind === "f_jan") {
    m = {
      subject: "Builds are open again",
      pre: `Launchwell builds are open from today. Yours starts from ${biz || "your reveal"}.`,
      kick: "New year",
      title: "Builds are <em>open</em> again.",
      body: [
        p(`${hi} happy new year. In December I said you'd hear first when builds opened again, and they're open from today.`),
        p(`This link still keeps your reveal answers, so Claude starts from ${yours}, or whichever of your three directions you pick.`),
        claim("Build it for $149"),
        pic("market", "Before: a Notes app note about market stall money. After: The Market Stall Money Tracker, showing $445 profit."),
        h("How it works"),
        steps(["Start your build for $149.", "Choose your direction, name, look and digital product in the build studio, from options made for your answers.",
          "Claude researches, builds and checks the whole thing. It's usually with you within 48 hours, and you can change the words and colours yourself after."]),
        h("What Claude does in your build"),
        CLAUDE,
        claim("Start my build"),
        p(`<span style="font-size:14px;color:#8a8580">Every build is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply.</span>`),
        closer("Most new year plans are still plans by February. This one arrives built."),
      ].join(""),
    };
  } else {
    m = {
      subject: "Closes at midnight",
      pre: "Last email about the founding round.",
      kick: "Last call",
      title: "Closes at <em>midnight</em>.",
      body: [
        p(`${hi} just a quick one. The founding round closes tonight at 11:59pm (AEDT), and this is the last email about it.`),
        p(`If you'd like ${yours} built and ready for the new year, here's your link.`),
        claim(),
        left,
        pic("teacher", "Before: a Notes app note about teacher holiday planning. After: The Term Planner for Teachers."),
        p("Whatever you decide, thanks for doing the reveal. Next time builds open, you'll hear about it here first."),
        closer("Tomorrow's version of you will know what you picked."),
      ].join(""),
    };
  }
  const html = shell({ pre: m.pre, kick: m.kick, title: m.title, body: m.body, unsub });
  const text = `${m.body.replace(/<img[^>]*alt="([^"]*)"[^>]*>/g, " [$1] ").replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/&#10003;/g, "-").replace(/\s+/g, " ").trim()}\n\n${kind === "f_soon" ? `See a full sample build: ${SAMPLE}` : kind === "f_jan" ? `Build it: ${buy}` : `Claim a founding build: ${buy}`}\n\nUnsubscribe: ${unsub}`;
  return { subject: m.subject, html, text, unsub };
}
