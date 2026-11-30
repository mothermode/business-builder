// HTML in, A4 PDF out, using headless Chromium. Also measures every page so the
// pipeline can catch text that runs past the bottom margin before a customer sees it.
import chromium from "@sparticuz/chromium";
import puppeteer from "puppeteer-core";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const FONT_DIR = join(HERE, "..", "fonts");

let fontCss = null;
function fonts() {
  if (fontCss) return fontCss;
  const face = (family, file, style) => {
    const b64 = readFileSync(join(FONT_DIR, file)).toString("base64");
    return `@font-face{font-family:"${family}";src:url(data:font/ttf;base64,${b64}) format("truetype");font-weight:100 900;font-style:${style};}`;
  };
  fontCss =
    face("Lora", "Lora-Variable.ttf", "normal") +
    face("Lora", "Lora-Italic-Variable.ttf", "italic") +
    face("DM Sans", "DMSans-Variable.ttf", "normal") +
    face("DM Sans", "DMSans-Italic-Variable.ttf", "italic");
  return fontCss;
}

const MEASURE = () => {
  const mm = 96 / 25.4;
  // Phone edition flows freely, so nothing can run off the bottom. Check for content
  // wider than the page instead (a wide table, a long unbroken link).
  if (document.body.classList.contains("edition-phone")) {
    return [...document.querySelectorAll("section.page")].map((s, i) => {
      const w = s.clientWidth;
      const wide = [...s.querySelectorAll("*")].filter((el) => el.scrollWidth > w + 2 || el.getBoundingClientRect().right > s.getBoundingClientRect().right + 2).length;
      return { page: i + 1, over: 0, free: null, wide };
    });
  }
  return [...document.querySelectorAll("section.page")].map((s, i) => {
    const content = s.querySelector(".content");
    if (!content) return { page: i + 1, over: 0, free: null };
    const sr = s.getBoundingClientRect();
    const padBottom = parseFloat(getComputedStyle(s).paddingBottom);
    const limit = sr.bottom - padBottom;
    let bottom = content.getBoundingClientRect().top;
    for (const el of content.querySelectorAll(":scope > *")) {
      const r = el.getBoundingClientRect();
      const mb = parseFloat(getComputedStyle(el).marginBottom) || 0;
      bottom = Math.max(bottom, r.bottom + mb);
    }
    const diff = (limit - bottom) / mm;
    return { page: i + 1, over: diff < -0.5 ? +(-diff).toFixed(1) : 0, free: Math.round(diff) };
  });
};

export async function renderHtml(html, { pdf = true } = {}) {
  const t0 = Date.now();
  const browser = await puppeteer.launch({
    args: chromium.args,
    executablePath: await chromium.executablePath(),
    headless: true,
  });
  try {
    const page = await browser.newPage();
    const withFonts = html.replace("<style>", `<style>${fonts()}`);
    await page.setContent(withFonts, { waitUntil: "load" });
    await page.emulateMediaType("print");
    await page.evaluate(() => document.fonts.ready);
    const measure = await page.evaluate(MEASURE);
    let pdfB64 = null;
    if (pdf) {
      const buf = await page.pdf({ preferCSSPageSize: true, printBackground: true });
      pdfB64 = Buffer.from(buf).toString("base64");
    }
    return { measure, pdf: pdfB64, ms: Date.now() - t0 };
  } finally {
    await browser.close();
  }
}

export default async function handler(req, res) {
  if (req.method !== "POST") {
    res.status(405).json({ error: "POST only" });
    return;
  }
  try {
    const body = typeof req.body === "string" ? JSON.parse(req.body) : req.body;
    const out = await renderHtml(body.html, { pdf: body.pdf !== false });
    res.status(200).json(out);
  } catch (e) {
    res.status(500).json({ error: String(e && e.message ? e.message : e).slice(0, 500) });
  }
}
