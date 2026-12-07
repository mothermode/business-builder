// Email templates for lw-emails. Plain functions so they can be previewed locally.
const SITE = "https://launchwellco.com";
export const FN = `${Deno.env.get("SUPABASE_URL") ?? "https://goijnhetzacyypvgsrko.supabase.co"}/functions/v1/lw-emails`;
const esc = (s: unknown) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" } as Record<string, string>)[c]);
const p = (t: string) => `<p style="margin:0 0 14px">${t}</p>`;
const h = (t: string) => `<h2 style="font-family:'Gilda Display',Georgia,serif;font-weight:normal;font-size:24px;line-height:1.2;margin:26px 0 8px;color:#1f3a8a">${t}</h2>`;
const btn = (href: string, label: string) => `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:24px 0 6px"><tr><td style="background:#1f3a8a;border-radius:99px"><a href="${href}" style="display:inline-block;padding:15px 28px;color:#faf4e8;text-decoration:none;font-size:16px">${esc(label)}</a></td></tr></table>`;

// Founding round phase: before (opens 14 Dec), open (founding spots on sale), full (closed, waiting for 1 Jan), all (open to everyone).
export type Phase = "before" | "open" | "full" | "all";
const WAIT: Record<string, string> = {
  before: "<strong>Founding builds open Monday 14 December at 9am (AEDT).</strong> There are only 10, and the link comes to your inbox the moment they open.",
  full: "<strong>The founding round is full.</strong> Builds open to everyone on 1 January, and you'll hear first.",
};

function shell(o: { pre: string; kick: string; title: string; body: string; unsub: string }) {
  return `<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"></head>
<body style="margin:0;background:#efe6d2;font-family:Helvetica,Arial,sans-serif;color:#1f3a8a">
<div style="display:none;max-height:0;overflow:hidden">${esc(o.pre)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#efe6d2"><tr><td align="center" style="padding:28px 14px">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:580px">
<tr><td style="background:#1f3a8a;border-radius:24px 24px 0 0;padding:32px 32px 36px;color:#faf4e8">
  <div style="font-family:'Gilda Display',Georgia,serif;font-size:20px;color:#faf4e8">Launchwell</div>
  <div style="margin-top:24px;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#d9c79f">${esc(o.kick)}</div>
  <h1 style="font-family:'Gilda Display',Georgia,serif;font-weight:normal;font-size:36px;line-height:1.1;margin:12px 0 0;color:#faf4e8">${o.title}</h1>
</td></tr>
<tr><td style="background:#faf4e8;border-radius:0 0 24px 24px;padding:32px;font-size:16px;line-height:1.6">${o.body}</td></tr>
<tr><td style="padding:22px 10px;font-size:12px;line-height:1.5;color:#4a5c9e;text-align:center">
  Launchwell · <a href="${SITE}" style="color:#4a5c9e">launchwellco.com</a> · Questions? Reply to this email.<br>
  Launchwell provides business education and tools and makes no promise of income or results.<br>
  <a href="${o.unsub}" style="color:#4a5c9e">Unsubscribe</a>
</td></tr></table></td></tr></table></body></html>`;
}

type Dir = { angle?: string; business?: { name_idea?: string; one_line?: string; niche?: string }; first_product?: { title?: string }; price?: { aud?: number }; fit?: { overall?: number } };

function card(d: Dir) {
  return `<div style="margin:0 0 14px;padding:20px 22px;border-radius:18px;background:#e9edf7">
    ${d.angle ? `<div style="font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:#4a5c9e">${esc(d.angle)}</div>` : ""}
    <div style="font-family:'Gilda Display',Georgia,serif;font-size:24px;line-height:1.2;margin:6px 0 6px">${esc(d.business?.name_idea)}</div>
    <div style="margin:0 0 10px">${esc(d.business?.one_line)}</div>
    <div style="font-size:14px;color:#4a5c9e">First product: ${esc(d.first_product?.title)}${d.price?.aud ? ` · A$${esc(d.price.aud)}` : ""}${d.fit?.overall ? ` · Fit ${esc(d.fit.overall)}` : ""}</div>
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
  const cta = buildsOpen ? founding + btn(buy, phase === "open" ? "Claim a founding build for A$149" : "Build it for A$149")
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
        h("A$149, once"),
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

// Founding round announcement emails, sent once to everyone on the reveal list.
// kind: "f_soon" (Fri 11 Dec), "f_open" (Mon 14 Dec 9am), "f_last" (Sat 19 Dec).
export function foundingEmail(kind: string, lead: { id: string; first_name: string; reveal: any }, spotsLeft = 10) {
  const name = (lead.first_name || "").trim();
  const hi = name ? `${esc(name)}, ` : "";
  const r = lead.reveal || {};
  const dirs: Dir[] = Array.isArray(r.directions) && r.directions.length ? r.directions : [r];
  const biz = dirs[0]?.business?.name_idea || "";
  const buy = `${SITE}/checkout?lead=${lead.id}`;
  const unsub = `${FN}?u=${lead.id}`;
  let m: { subject: string; pre: string; kick: string; title: string; body: string };
  if (kind === "f_soon") {
    m = {
      subject: "10 founding builds, opening Monday",
      pre: "Monday 14 December, 9am. Ten builds, then the doors close until January.",
      kick: "Founding round",
      title: "Ten builds. <em>Monday, 9am.</em>",
      body: [
        p(`${hi}you did your free reveal, so you're hearing this first.`),
        p("On Monday 14 December at 9am (AEDT), Launchwell opens 10 founding builds. Once those 10 go, or Sunday 20 December arrives, builds close again until 1 January."),
        p(biz ? `If ${esc(biz)} is the direction you keep coming back to, this is the chance to have it built before Christmas: the digital product, the brand, the sales page, the emails and 30 days of posts.` : "This is the chance to have your business built before Christmas: the digital product, the brand, the sales page, the emails and 30 days of posts."),
        h("Why only 10"),
        p("The founding builds are the first real ones. Each gets checked closely before it goes out, and that takes time. Ten is what can be done properly before the holidays."),
        p("A$149, once. The link comes to this inbox at 9am Monday."),
        btn(`${SITE}/sample`, "See a full sample build"),
      ].join(""),
    };
  } else if (kind === "f_open") {
    m = {
      subject: "Founding builds are open",
      pre: "10 builds, until Sunday 20 December or until they go.",
      kick: "Open now",
      title: "Founding builds are <em>open</em>.",
      body: [
        p(`${hi}the founding round is open. There are 10 builds, and this link keeps your reveal answers so your build starts from them.`),
        btn(buy, "Claim a founding build for A$149"),
        p("Here's how it goes. You pay, then pick your direction, name, look and digital product in the build studio. Your build is checked and delivered, usually within 48 hours."),
        p("Every build is personalised, so there are no change-of-mind refunds. Your rights under Australian Consumer Law still apply."),
        p("Closes Sunday 20 December at 11:59pm (AEDT), or sooner if the 10 go."),
      ].join(""),
    };
  } else {
    m = {
      subject: spotsLeft > 0 ? `${spotsLeft} founding ${spotsLeft === 1 ? "build" : "builds"} left` : "Founding round closes tomorrow",
      pre: "The founding round closes Sunday night. Then it's January.",
      kick: "Last call",
      title: "Closes <em>Sunday night</em>.",
      body: [
        p(`${hi}the founding round closes Sunday 20 December at 11:59pm (AEDT). After that, builds don't open again until 1 January.`),
        spotsLeft > 0 ? p(`<strong>${spotsLeft} of 10 left.</strong>`) : "",
        p(biz ? `If ${esc(biz)} has been sitting in the back of your mind since your reveal, this is the last chance to have it built this year.` : "If your business idea has been sitting in the back of your mind since your reveal, this is the last chance to have it built this year."),
        btn(buy, "Claim a founding build for A$149"),
      ].join(""),
    };
  }
  const html = shell({ pre: m.pre, kick: m.kick, title: m.title, body: m.body, unsub });
  const text = `${m.body.replace(/<[^>]+>/g, " ").replace(/&amp;/g, "&").replace(/\s+/g, " ").trim()}\n\n${kind === "f_soon" ? `See a full sample build: ${SITE}/sample` : `Claim a founding build: ${buy}`}\n\nUnsubscribe: ${unsub}`;
  return { subject: m.subject, html, text, unsub };
}
