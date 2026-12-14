// Launchwell reveal follow-ups. Called hourly by pg_cron (x-cron-secret header).
// Keys live in business_builder.config (resend_key, cron_secret), read with the service role.
// Four emails to consenting reveal leads who haven't bought: the reveal itself, then day 1, 3 and 6.
// Also handles unsubscribe (?u=<lead id>): a GET goes to launchwellco.com/unsubscribe to confirm, a POST unsubscribes.
import { createClient } from "npm:@supabase/supabase-js@2";
import { email, foundingEmail, type Phase } from "./emails.ts";

const SITE = "https://launchwellco.com";
// Founding round (same dates as pipeline/config.json "founding"). Before it opens, emails show the sample build and the
// open date; while it's open they carry a buy button and spots left; once full they point to 1 January.
const F = { opens: "2026-12-13T22:00:00Z", closes: "2026-12-20T12:59:00Z", spots: 10, all: "2026-12-31T13:00:00Z",
  soon: "2026-12-10T22:00:00Z", sample: "2026-12-15T08:30:00Z", worries: "2026-12-17T08:30:00Z",
  last: "2026-12-18T22:00:00Z", final: "2026-12-20T07:00:00Z", jan: "2026-12-31T22:00:00Z" };
const T = (s: string) => new Date(s).getTime();
const FROM = "Launchwell <hello@launchwellco.com>";
const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!);
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

let cfg: { resend_key?: string; cron_secret?: string } | null = null;
async function config() {
  if (cfg?.resend_key) return cfg;
  const { data, error } = await db.rpc("bb_email_config");
  if (error) throw error;
  cfg = data || {};
  return cfg!;
}

async function phaseNow(): Promise<{ phase: Phase; left: number }> {
  const now = Date.now();
  if (now >= T(F.all)) return { phase: "all", left: 0 };
  if (now < T(F.opens)) return { phase: "before", left: F.spots };
  const { data } = await db.rpc("bb_founding_taken", { p_since: F.opens });
  const left = Math.max(F.spots - Number(data || 0), 0);
  return { phase: now < T(F.closes) && left > 0 ? "open" : "full", left };
}

async function send(resend_key: string, kind: string, lead: { id: string; email: string }, m: { subject: string; html: string; text: string; unsub: string }) {
  const { data: fresh } = await db.rpc("bb_email_sent", { p_lead: lead.id, p_kind: kind });
  if (!fresh) return false;
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { Authorization: `Bearer ${resend_key}`, "Content-Type": "application/json", "Idempotency-Key": `lw-${kind}-${lead.id}` },
    body: JSON.stringify({ from: FROM, to: [lead.email], subject: m.subject, html: m.html, text: m.text,
      headers: { "List-Unsubscribe": `<${m.unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } }),
  });
  if (!res.ok) console.error("resend", res.status, await res.text());
  return res.ok;
}

async function sendFounding(resend_key: string, phase: Phase, left: number) {
  const now = Date.now();
  let kind = "";
  const within = (start: string, hours: number) => now >= T(start) && now < T(start) + hours * 3600e3;
  if (now >= T(F.soon) && now < T(F.opens)) kind = "f_soon";
  else if (phase === "all" && within(F.jan, 48)) kind = "f_jan";
  else if (phase !== "open") kind = "";
  else if (within(F.opens, 6)) kind = "f_open";
  else if (within(F.sample, 12)) kind = "f_sample";
  else if (within(F.worries, 12)) kind = "f_worries";
  else if (now >= T(F.last) && now < T(F.final)) kind = "f_last";
  else if (now >= T(F.final)) kind = "f_final";
  if (!kind) return 0;
  const { data, error } = await db.rpc("bb_founding_list");
  if (error) throw error;
  let sent = 0;
  for (const lead of data || []) if (await send(resend_key, kind, lead, foundingEmail(kind, lead, left))) sent++;
  return sent;
}

async function sendDue() {
  const { resend_key } = await config();
  if (!resend_key) return { error: "No Resend key in business_builder.config yet" };
  const { phase, left } = await phaseNow();
  const founding = await sendFounding(resend_key, phase, left);
  const { data, error } = await db.rpc("bb_followups_due");
  if (error) throw error;
  let sent = 0;
  for (const lead of data || []) {
    if (await send(resend_key, `followup${lead.step}`, lead, email(lead.step, lead, phase, left))) sent++;
  }
  return { phase, left, checked: (data || []).length, sent, founding };
}

const CORS = { "Access-Control-Allow-Origin": SITE, "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "content-type" };

Deno.serve(async (req) => {
  const url = new URL(req.url);
  const u = url.searchParams.get("u");
  if (u) {
    if (req.method === "OPTIONS") return new Response(null, { headers: CORS });
    // A GET is a link click (or a mail scanner): show the confirm page. Only a POST unsubscribes.
    if (req.method !== "POST") return Response.redirect(`${SITE}/unsubscribe/?u=${encodeURIComponent(u)}`, 303);
    if (UUID.test(u)) await db.rpc("bb_unsubscribe", { p_lead: u });
    return new Response("ok", { headers: CORS });
  }
  try {
    const { cron_secret } = await config();
    if (!cron_secret || req.headers.get("x-cron-secret") !== cron_secret) return new Response("Not allowed", { status: 401 });
    return Response.json(await sendDue());
  } catch (e) {
    console.error(e);
    return Response.json({ error: String(e) }, { status: 500 });
  }
});
