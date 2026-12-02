// Instagram comment keyword auto-reply for @launchwellco.
// Someone comments the keyword (default LAUNCH) on a post or reel:
// they get one private DM with the reveal link and a short public reply.
//
// Env vars (Vercel):
//   IG_VERIFY_TOKEN   optional, the phrase typed into the Meta webhook setup
//                     (not a secret: POSTs are checked with the app secret signature)
//   IG_APP_SECRET     Instagram app secret from the Meta app dashboard
//   IG_ACCESS_TOKEN   system-user or Page access token with instagram_manage_messages
//                     and instagram_manage_comments for @launchwellco
//   IG_PAGE_ID        Facebook Page ID linked to @launchwellco (private replies go via the Page)
//   IG_KEYWORD        optional, defaults to LAUNCH
//   REVEAL_URL        optional, defaults to https://launchwellco.com

import crypto from "node:crypto";

const GRAPH = "https://graph.facebook.com/v23.0";
const VERIFY = process.env.IG_VERIFY_TOKEN || "launchwell-replies";
const KEYWORD = (process.env.IG_KEYWORD || "LAUNCH").trim();
const REVEAL_URL = process.env.REVEAL_URL || "https://launchwellco.com";

const DM_TEXT =
  `Here's your free business reveal. Answer a few questions and compare ` +
  `three business directions picked from your answers: ${REVEAL_URL}`;

const PUBLIC_REPLIES = [
  "Sent! Check your DMs for the link",
  "It's in your DMs now",
  "Link is in your DMs",
  "Just sent it to your DMs",
];

function readRawBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (c) => chunks.push(c));
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

function signatureOk(raw, header) {
  const secret = process.env.IG_APP_SECRET;
  if (!secret || !header || !header.startsWith("sha256=")) return false;
  const expected = crypto.createHmac("sha256", secret).update(raw).digest("hex");
  const given = header.slice(7);
  if (given.length !== expected.length) return false;
  return crypto.timingSafeEqual(Buffer.from(given), Buffer.from(expected));
}

function hasKeyword(text) {
  if (!text) return false;
  const escaped = KEYWORD.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(^|[^a-z0-9])${escaped}([^a-z0-9]|$)`, "i").test(text);
}

async function graphPost(path, body) {
  const res = await fetch(`${GRAPH}/${path}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${process.env.IG_ACCESS_TOKEN}`,
    },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) console.error("graph error", path, res.status, JSON.stringify(data));
  return res.ok;
}

async function handleComment(igUserId, value) {
  const commentId = value?.id;
  const fromId = value?.from?.id;
  if (!commentId || !hasKeyword(value?.text)) return;
  if (fromId && fromId === igUserId) return; // own comments and replies
  if (value?.parent_id) return; // only top-level comments

  // Private reply: one DM per comment, allowed within 7 days of the comment.
  const sender = process.env.IG_PAGE_ID || "me";
  await graphPost(`${sender}/messages`, {
    recipient: { comment_id: commentId },
    message: { text: DM_TEXT },
  });

  const reply = PUBLIC_REPLIES[Math.floor(Math.random() * PUBLIC_REPLIES.length)];
  await graphPost(`${commentId}/replies`, { message: reply });
}

export default async function handler(req, res) {
  if (req.method === "GET") {
    const url = new URL(req.url, "https://x");
    const mode = url.searchParams.get("hub.mode");
    const token = url.searchParams.get("hub.verify_token");
    const challenge = url.searchParams.get("hub.challenge");
    if (mode === "subscribe" && token && token === VERIFY) {
      res.statusCode = 200;
      res.setHeader("Content-Type", "text/plain");
      return res.end(challenge);
    }
    res.statusCode = 403;
    return res.end("Forbidden");
  }

  if (req.method !== "POST") {
    res.statusCode = 405;
    return res.end();
  }

  const raw = await readRawBody(req);
  if (!signatureOk(raw, req.headers["x-hub-signature-256"])) {
    res.statusCode = 401;
    return res.end("Bad signature");
  }

  let payload;
  try {
    payload = JSON.parse(raw.toString("utf8"));
  } catch {
    res.statusCode = 400;
    return res.end();
  }

  const jobs = [];
  for (const entry of payload.entry || []) {
    for (const change of entry.changes || []) {
      if (change.field === "comments" || change.field === "live_comments") {
        jobs.push(handleComment(String(entry.id), change.value));
      }
    }
  }
  await Promise.allSettled(jobs);

  res.statusCode = 200;
  res.end("ok");
}
