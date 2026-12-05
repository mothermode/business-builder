// Launchwell before-and-after carousels (1080x1350), cobalt and champagne, Gilda Display + DM Sans.
const puppeteer = require("/home/claude/your-reset-era/node_modules/puppeteer-core");
const fs = require("fs");
const F = "/home/claude/yre-social/node_modules/@fontsource";
const D = "/home/claude/lw-social";
const COB = "#1f3a8a", DEEP = "#172c6b", CH = "#faf4e8", SOFT = "#cfd8ee", TINT = "#e9edf7";

const css = `
@font-face{font-family:G;src:url(file://${F}/gilda-display/files/gilda-display-latin-400-normal.woff2)}
@font-face{font-family:S;font-weight:400;src:url(file://${F}/dm-sans/files/dm-sans-latin-400-normal.woff2)}
@font-face{font-family:S;font-weight:500;src:url(file://${F}/dm-sans/files/dm-sans-latin-500-normal.woff2)}
@font-face{font-family:S;font-weight:700;src:url(file://${F}/dm-sans/files/dm-sans-latin-700-normal.woff2)}
*{box-sizing:border-box;margin:0}
body{width:1080px;height:1350px;overflow:hidden;font-family:S;position:relative}
.c{background:${COB};color:${CH}} .p{background:${CH};color:${COB}}
.brand{position:absolute;top:70px;left:84px;display:flex;align-items:center;gap:14px;font:500 22px S;letter-spacing:.04em}
.brand i{width:38px;height:38px;border-radius:50%;background:${CH};display:inline-flex;align-items:center;justify-content:center;color:${COB};font-style:normal;font-size:20px}
.p .brand i{background:${COB};color:${CH}}
.kick{display:inline-block;font:500 20px S;letter-spacing:.16em;text-transform:uppercase;padding:12px 24px;border-radius:99px;background:${CH};color:${COB}}
.p .kick{background:${COB};color:${CH}}
h1{font:400 104px/1.02 G;letter-spacing:-.01em} h2{font:400 78px/1.06 G}
em{font-style:normal;color:${SOFT}} .p em{color:#5b6fb3}
p{font:400 32px/1.45 S}
.mid{position:absolute;left:84px;right:84px;top:50%;transform:translateY(-50%)}
.note{position:absolute;bottom:64px;left:84px;right:84px;font:400 21px S;opacity:.7}
.swipe{position:absolute;bottom:70px;right:84px;font:500 20px S;letter-spacing:.16em;text-transform:uppercase}
.phone{position:absolute;right:96px;top:150px;width:430px;height:930px;border-radius:58px;background:#0e1838;padding:14px;box-shadow:0 40px 80px rgba(10,20,60,.35)}
.phone img{width:100%;height:100%;object-fit:cover;object-position:top;border-radius:46px;display:block}
.left{position:absolute;left:84px;top:50%;transform:translateY(-50%);width:420px}
.notes{position:absolute;left:150px;right:150px;top:230px;bottom:250px;background:#fff;border-radius:40px;box-shadow:0 30px 70px rgba(10,20,60,.18);padding:56px 60px;color:#222;font-family:-apple-system,Helvetica,Arial,sans-serif}
.notes .top{color:#d4a017;font-size:26px;font-weight:600;margin-bottom:26px}
.notes h3{font-size:42px;font-weight:700;margin-bottom:24px;font-family:inherit}
.notes li{font-size:31px;line-height:1.5;margin-bottom:10px;color:#333}
.list{margin-top:34px;display:grid;gap:16px}
.list div{display:flex;gap:18px;align-items:baseline;font:400 31px/1.35 S}
.list b{flex:none;width:44px;height:44px;border-radius:50%;background:${CH};color:${COB};display:inline-flex;align-items:center;justify-content:center;font:500 20px S}
.p .list b{background:${COB};color:${CH}}
.btn{display:inline-block;margin-top:40px;font:500 28px S;padding:22px 40px;border-radius:99px;background:${CH};color:${COB}}
`;
const img = (f) => "data:image/png;base64," + fs.readFileSync(`${D}/${f}`).toString("base64");
const brand = '<div class="brand"><i>L↗</i>Launchwell</div>';
const S = {
  cover: (kick, h, sub) => `<body class="c">${brand}<div class="mid"><span class="kick">${kick}</span><h1 style="margin-top:44px">${h}</h1>${sub ? `<p style="margin-top:34px;color:${SOFT};max-width:820px">${sub}</p>` : ""}</div><div class="swipe">Swipe ⟶</div><div class="note">Made-up customer. Real Launchwell build.</div></body>`,
  notes: (title, items, cap) => `<body class="p">${brand}<div class="notes"><div class="top">‹ Notes</div><h3>${title}</h3><ul>${items.map((i) => `<li>${i}</li>`).join("")}</ul></div><div class="note" style="bottom:120px;font:400 32px S;opacity:1;text-align:center">${cap}</div></body>`,
  phone: (bg, kick, h, body, shot) => `<body class="${bg}">${brand}<div class="left"><span class="kick">${kick}</span><h2 style="margin-top:30px;font-size:66px">${h}</h2><p style="margin-top:26px;font-size:29px">${body}</p></div><div class="phone"><img src="${img(shot)}"></div></body>`,
  list: (bg, h, items) => `<body class="${bg}">${brand}<div class="mid"><h2>${h}</h2><div class="list">${items.map((x, i) => `<div><b>${i + 1}</b><span>${x}</span></div>`).join("")}</div></div></body>`,
  end: (h, body, btn) => `<body class="c">${brand}<div class="mid"><h2 style="font-size:92px">${h}</h2><p style="margin-top:34px;color:${SOFT}">${body}</p><span class="btn">${btn}</span></div></body>`,
};
const INSIDE = ["The business on one page, with research and a price", "A brand kit: name, colours, fonts and logo files", "A sales page, ready to paste", "A free tool and the emails that turn followers into buyers", "30 days of posts and a 14-day launch plan"];
const END = ["What would yours be?", "Answer a few questions and see three business directions that fit you. Free.", "Free reveal, link in bio"];
const SETS = {
  "lw01-wedding-flowers": [
    S.cover("Before and after", "Her business idea lived in her <em>Notes app.</em>", "A florist kept getting the same message from brides. Here's what it became."),
    S.notes("diy flowers thing??", ["brides keep asking if they can do their own", "how many stems in a bouquet?? 30?", "cost per stem ~$3?", "timeline - when to order", "maybe a pdf? or a course?"], "Before: five dot points and a maybe."),
    S.phone("c", "After", "A phone planner, in her own brand.", "Couples put in their pieces and it counts the stems, the cost and what's left in the budget.", "leah-home.png"),
    S.phone("p", "The part brides pay for", "$987, worked out in seconds.", "One bouquet, three bridesmaids, six buttonholes, ten tables. Every number is theirs to change.", "leah-calc.png"),
    S.list("c", "And everything to sell it.", INSIDE),
    S.end(...END),
  ],
  "lw02-night-shift": [
    S.cover("Before and after", "A nurse on nights, and the question her ward <em>kept asking.</em>", "What do you bring for night shift? Here's what that question became."),
    S.notes("night shift food", ["everyone asks what i bring", "meal plans don't work w rosters", "2 meals per night shift?", "freezer vs fridge??", "no diet stuff!!"], "Before: a good question and no plan."),
    S.phone("c", "After", "A meal planner that starts from her roster.", "Shifts go in. Portions, recipes and what to freeze come out. No calorie counting.", "kate-home.png"),
    S.phone("p", "The part nurses pay for", "Three nights, one day. Nine portions.", "It counts packed meals per shift and splits fridge from freezer, every roster.", "kate-calc.png"),
    S.list("c", "And everything to sell it.", INSIDE),
    S.end(...END),
  ],
  "lw03-no-niche": [
    S.cover("The hard one", "No niche. No experience she rated. <em>Two hours a week.</em>", "Not every business idea starts with an expert. Here's what an honest build looks like."),
    S.notes("business idea?", ["no idea what i'd sell", "nobody asks me for advice", "good at making a small wage stretch", "moved out at 19, paid rent since", "under 3 hrs a week"], "Before: one thing she's actually good at."),
    S.phone("c", "After", "A planner for moving out of home.", "Built on what she's lived, priced at A$15, and narrowed to something two hours a week can sell.", "sam-home.png"),
    S.phone("p", "The part buyers pay for", "About $3,010 to get the keys.", "Bond, rent in advance, moving and a buffer, from one real listing and their own pay.", "sam-calc.png"),
    S.list("c", "And straight about the odds.", ["The build says plainly: this sells slowly, in small numbers", "So it starts small: one product, one listing, one free tool", "A first goal of five sales, not a forecast", "A 14-day launch she can do in two hours a week", "Ways to check what's working before changing the price"]),
    S.end(...END),
  ],
  "lw04-faceless": [
    S.cover("Before and after", "No face. No name. <em>Still a business.</em>", "She wanted to stay completely anonymous. Here's what her build looked like."),
    S.notes("house stuff", ["friends always say my house is tidy", "2 kids + full time work", "15 min a night thing", "DON'T want to be on camera", "no real name anywhere"], "Before: a knack, and a hard no to the camera."),
    S.phone("c", "After", "A planner under a brand name, not hers.", "A quiz finds the room where the house falls apart, then a 15 minute nightly reset is built around it.", "mel-home.png"),
    S.list("p", "Built for faceless.", ["Every post is hands, rooms and text on screen", "Emails and captions signed by the brand, not a person", "A filming guide: three clips a week, no face, no voice", "A note on the one limit: a business name register shows the owner's name", "30 days of posts and a 14-day launch plan"]),
    S.list("c", "And everything to sell it.", INSIDE),
    S.end(...END),
  ],
};
(async () => {
  const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", args: ["--no-sandbox", "--allow-file-access-from-files"] });
  const p = await b.newPage(); await p.setViewport({ width: 1080, height: 1350 });
  fs.mkdirSync(`${D}/out`, { recursive: true });
  for (const [name, slides] of Object.entries(SETS)) {
    for (let i = 0; i < slides.length; i++) {
      fs.writeFileSync("/tmp/lws.html", `<!doctype html><html><head><meta charset="utf-8"><style>${css}</style></head>${slides[i]}</html>`);
      await p.goto("file:///tmp/lws.html", { waitUntil: "load" }); await p.evaluate(() => document.fonts.ready);
      await p.screenshot({ path: `${D}/out/${name}-${String(i + 1).padStart(2, "0")}.jpg`, type: "jpeg", quality: 92 });
    }
  }
  await b.close();
})();
