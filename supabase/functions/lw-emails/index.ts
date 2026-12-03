// Launchwell reveal follow-ups. Called hourly by pg_cron (x-cron-secret header).
// Keys live in business_builder.config (resend_key, cron_secret), read with the service role.
// Four emails to consenting reveal leads who haven't bought: the reveal itself, then day 1, 3 and 6.
// Also handles unsubscribe (?u=<lead id>): a GET goes to launchwellco.com/unsubscribe to confirm, a POST unsubscribes.
import { createClient } from "npm:@supabase/supabase-js@2";
import { email } from "./emails.ts";

const SITE = "https://launchwellco.com";
// Waitlist mode: until the LW_BUILDS_OPEN secret is "1", only the reveal email (step 0) goes out, without a buy button.
// Later steps wait and send once builds open.
const BUILDS_OPEN = Deno.env.get("LW_BUILDS_OPEN") === "1";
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

async function sendDue() {
  const { resend_key } = await config();
  if (!resend_key) return { error: "No Resend key in business_builder.config yet" };
  const { data, error } = await db.rpc("bb_followups_due");
  if (error) throw error;
  let sent = 0;
  for (const lead of data || []) {
    if (!BUILDS_OPEN && lead.step > 0) continue;
    const kind = `followup${lead.step}`;
    const { data: fresh } = await db.rpc("bb_email_sent", { p_lead: lead.id, p_kind: kind });
    if (!fresh) continue;
    const m = email(lead.step, lead, BUILDS_OPEN);
    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${resend_key}`, "Content-Type": "application/json", "Idempotency-Key": `lw-${kind}-${lead.id}` },
      body: JSON.stringify({ from: FROM, to: [lead.email], subject: m.subject, html: m.html, text: m.text,
        headers: { "List-Unsubscribe": `<${m.unsub}>`, "List-Unsubscribe-Post": "List-Unsubscribe=One-Click" } }),
    });
    if (res.ok) sent++;
    else console.error("resend", res.status, await res.text());
  }
  return { checked: (data || []).length, sent };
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
