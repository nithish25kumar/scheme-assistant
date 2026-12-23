"use strict";
// Everything the server sends is put on the page as text, never as HTML.
const UI = {
  en: {
    brand: "Scheme Assistant", title: "Which government schemes can you get?", notice: "Central and Tamil Nadu schemes. This is not a government website.",
    placeholder: "Type your question or answer", send: "Send", restart: "Start again",
    privacy: "Your answers are not saved. Never type your Aadhaar number, bank number or OTP.",
    known: n => `What I understood (${n})`, knownHelp: "Remove anything that is wrong.", remove: "Remove",
    next: "Continue", unsure: "I don't know", none: "None of these", results: "Show results now",
    open: n => n === 1 ? "1 scheme still to decide" : `${n} schemes still to decide`, wait: "Checking the documents…",
    yes: "You meet the rules", more: "More details needed", no: "You do not meet the rules",
    yesH: "You meet the published rules for", moreH: "Not decided yet", noH: n => `Rules not met (${n})`,
    nothing: "No scheme here matches the answers you gave. Your local office may know of others.",
    why: "Why, with the official source", whyNot: "Rule not met", missing: "Still to find out", confirm: "Check this before you apply",
    docs: "Documents needed", noDocs: "I don't know. The documents I have don't say. Ask when you apply.", how: "How to apply",
    noHow: "I don't know. The documents I have don't say.", official: "Official application page", source: "Official source", checked: "checked", page: "page",
    quoteLang: "Quoted from the official document", rules: "Who can get it", about: "Benefit, documents and how to apply",
    check: "Check if I can get this", also: "Did you mean another scheme?", all: "Check other schemes too",
    guide: "This is a guide based on the published rules. The government office makes the final decision.",
    offline: "I can't reach the server. Check your internet connection and try again.", tryAgain: "Try again",
    examples: "Or ask, for example:", ex: ["I am a 45 year old farmer with 2 acres", "How much is the old age pension?", "Can I get a free gas connection?"],
  },
  ta: {
    brand: "திட்ட உதவியாளர்", title: "உங்களுக்கு எந்த அரசுத் திட்டங்கள் கிடைக்கும்?", notice: "மத்திய, தமிழ்நாடு அரசுத் திட்டங்கள். இது அரசு இணையதளம் அல்ல.",
    placeholder: "இங்கே எழுதுங்கள்", send: "அனுப்பு", restart: "மீண்டும் தொடங்கு",
    privacy: "உங்கள் பதில்கள் சேமிக்கப்படுவதில்லை. ஆதார், வங்கி எண், ஓடிபி எதையும் எழுத வேண்டாம்.",
    known: n => `நான் புரிந்துகொண்டவை (${n})`, knownHelp: "தவறாக இருப்பதை நீக்குங்கள்.", remove: "நீக்கு",
    next: "தொடர்க", unsure: "தெரியாது", none: "இவை எதுவும் இல்லை", results: "இப்போதே முடிவைக் காட்டு",
    open: n => `இன்னும் ${n} திட்டம் பார்க்க வேண்டும்`, wait: "ஆவணங்களைப் பார்க்கிறேன்…",
    yes: "விதிகள் பொருந்துகின்றன", more: "மேலும் விவரம் தேவை", no: "விதிகள் பொருந்தவில்லை",
    yesH: "இந்தத் திட்டங்களின் விதிகள் உங்களுக்குப் பொருந்துகின்றன", moreH: "இன்னும் முடிவாகவில்லை", noH: n => `விதிகள் பொருந்தாதவை (${n})`,
    nothing: "நீங்கள் சொன்ன விவரங்களுக்கு இங்குள்ள எந்தத் திட்டமும் பொருந்தவில்லை. உள்ளூர் அலுவலகத்தில் வேறு திட்டங்களைக் கேளுங்கள்.",
    why: "காரணமும் அதிகாரப்பூர்வ ஆதாரமும்", whyNot: "பொருந்தாத விதி", missing: "இன்னும் தெரிய வேண்டியவை", confirm: "விண்ணப்பிக்கும் முன் உறுதி செய்யுங்கள்",
    docs: "தேவையான ஆவணங்கள்", noDocs: "எனக்குத் தெரியாது. என்னிடம் உள்ள ஆவணங்களில் இல்லை. விண்ணப்பிக்கும்போது கேளுங்கள்.", how: "விண்ணப்பிப்பது எப்படி",
    noHow: "எனக்குத் தெரியாது. என்னிடம் உள்ள ஆவணங்களில் இல்லை.", official: "அதிகாரப்பூர்வ விண்ணப்பப் பக்கம்", source: "அதிகாரப்பூர்வ ஆதாரம்", checked: "சரிபார்த்த நாள்", page: "பக்கம்",
    quoteLang: "அதிகாரப்பூர்வ ஆவணத்தில் உள்ளபடி (ஆங்கிலத்தில் இருக்கலாம்)", rules: "யாருக்குக் கிடைக்கும்", about: "பலன், ஆவணங்கள், விண்ணப்பிக்கும் முறை",
    check: "எனக்குக் கிடைக்குமா என்று பார்", also: "வேறு திட்டத்தைக் கேட்டீர்களா?", all: "மற்ற திட்டங்களையும் பார்",
    guide: "இது வெளியிடப்பட்ட விதிகளின் அடிப்படையிலான வழிகாட்டி. இறுதி முடிவை அரசு அலுவலகமே எடுக்கும்.",
    offline: "சேவையகத்தை அணுக முடியவில்லை. இணைய இணைப்பைப் பார்த்து மீண்டும் முயலுங்கள்.", tryAgain: "மீண்டும் முயல்க",
    examples: "அல்லது இப்படிக் கேளுங்கள்:", ex: ["நான் 45 வயது விவசாயி, 2 ஏக்கர் நிலம் உள்ளது", "முதியோர் உதவித்தொகை எவ்வளவு?", "இலவச கேஸ் இணைப்பு கிடைக்குமா?"],
  },
};
const $ = id => document.getElementById(id);
const log = $("log");
const fresh = lang => ({ lang, profile: {}, skipped: [], focus: [] });
let state = fresh((navigator.language || "").startsWith("ta") ? "ta" : "en");
let busy = false, lastBlocks = [], turnNo = 0;
const t = () => UI[state.lang];

function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v; else if (k === "on") e.addEventListener("click", v); else if (k in e) e[k] = v; else e.setAttribute(k, v);
  }
  e.append(...kids.filter(k => k != null));
  return e;
}
// Drawings come from icons.svg. They repeat what the words say, so screen readers skip them.
const ICONS = ["farm", "study", "mother", "girl", "support", "elder", "work", "home", "insurance", "wedding"];
function icon(name) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"), use = document.createElementNS("http://www.w3.org/2000/svg", "use");
  use.setAttribute("href", `icons.svg#${name}`);
  svg.setAttribute("aria-hidden", "true");
  svg.append(use);
  return svg;
}
const wide = matchMedia("(min-width: 960px)");
const button = (label, cls, on) => el("button", { type: "button", class: cls, on }, label);
const list = items => el("ul", {}, ...items.map(x => el("li", {}, x)));

function link(url, label) {
  if (!/^https:\/\//.test(url)) return el("span", {}, label);
  return el("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, label);
}
function source(s) {
  const site = new URL(s.url).hostname.replace(/^www\./, "");
  const date = new Date(s.checked + "T00:00:00").toLocaleDateString(state.lang === "ta" ? "ta-IN" : "en-IN", { day: "numeric", month: "short", year: "numeric" });
  return el("span", { class: "small" }, link(s.url, site), s.page ? `, ${t().page} ${s.page}` : "", ` (${t().checked}: ${date})`);
}
const reason = r => el("li", {}, r.text, el("div", { class: "quote" }, `“${r.quote}” `, source(r)));

function apply(s) {
  const how = s.how ? el("p", {}, s.how, " ", s.apply_url ? link(s.apply_url, t().official) : null) : el("p", {}, t().noHow);
  return [el("h4", {}, t().how), how];
}
const papers = s => [el("h4", {}, t().docs), s.documents_note ? el("p", { class: "note" }, s.documents_note) : "", s.documents.length ? list(s.documents) : el("p", {}, t().noDocs),
  s.documents_url ? el("p", { class: "small" }, `${t().source}: `, link(s.documents_url, new URL(s.documents_url).hostname.replace(/^www\./, ""))) : ""];
const sources = s => el("p", { class: "small" }, `${t().source}: `, ...s.sources.flatMap((x, i) => [i ? "; " : "", source(x)]));

function card(s, kind) {
  const u = t(), c = el("article", { class: `box ${kind}` }, el("div", { class: "head" }, icon(kind === "eligible" ? "yes" : kind), el("span", { class: "tag" }, u[kind === "eligible" ? "yes" : kind]), el("h3", {}, s.name)));
  if (kind !== "no") c.append(el("p", {}, s.benefit));
  if (kind === "no") c.append(el("h4", {}, u.whyNot), el("ul", {}, ...s.failed.map(reason)));
  if (kind === "more") c.append(el("h4", {}, u.missing), list(s.unknown));
  if (kind !== "no" && s.confirm.length) c.append(el("h4", {}, u.confirm), list(s.confirm));
  if (kind !== "no" && s.note) c.append(el("p", { class: "small" }, s.note));
  if (kind === "eligible") c.append(...papers(s), ...apply(s));
  if (kind !== "no" && s.met.length) c.append(el("details", {}, el("summary", {}, u.why), el("ul", {}, ...s.met.map(reason))));
  if (kind === "more") c.append(el("details", {}, el("summary", {}, u.about), ...papers(s), ...apply(s)));
  return c;
}

function tickBoxes(b, action, first) {
  const box = el("div", { class: "box" }, el("p", { class: "ask" }, b.text));
  const inputs = b.options.map(o => el("input", { type: "checkbox", value: o.key, checked: (b.picked || []).includes(o.key) }));
  const go = button(t().next, "main", () => {
    const on = inputs.filter(i => i.checked);
    send({ action, choices: on.map(i => i.value) }, on.map(i => i.parentNode.textContent).join(", ") || t().none);
  });
  const sync = () => { go.disabled = !inputs.some(i => i.checked); };
  inputs.forEach(i => i.addEventListener("change", sync));
  sync();
  box.append(el("div", { class: "choices" }, ...inputs.map((i, k) => el("label", { class: "check" }, i, ICONS.includes(i.value) ? icon(i.value) : null, el("span", {}, b.options[k].label)))), el("div", { class: "actions" }, go, ...first));
  return box;
}
function progress(b) {
  return b.can_finish ? [el("p", { class: "small" }, t().open(b.open)), button(t().results, "link", () => send({ action: "results" }, t().results))] : [];
}

const draw = {
  text: b => el("div", { class: "box" }, el("p", {}, b.text)),
  refusal: b => {
    // Turn site names in the message into links.
    const parts = b.text.split(/((?:https:\/\/)?[a-z0-9.-]+\.(?:gov|nic)\.in)/g);
    return el("div", { class: "box refusal" }, icon("ask"), el("p", {}, ...parts.map((p, i) => i % 2 ? link(p.startsWith("https") ? p : `https://${p}`, p) : p)));
  },
  situations: b => {
    const box = tickBoxes(b, "situations", []);
    box.classList.add("tiles");
    if (turnNo === 1) box.append(el("p", { class: "small examples" }, t().examples), el("div", { class: "actions" }, ...t().ex.map(x => button(x, "link", () => send({ action: "message", text: x }, x)))));
    return box;
  },
  family: b => {
    const box = tickBoxes(b, "family", [button(t().none, "choice", () => send({ action: "family", choices: [] }, t().none)),
      button(t().unsure, "choice quiet", () => send({ action: "family", choices: ["unknown"] }, t().unsure))]);
    box.append(...progress(b));
    return box;
  },
  question: b => {
    const box = el("div", { class: "box" }, el("p", { class: "ask", id: `q${turnNo}` }, b.text));
    const skip = button(t().unsure, "choice quiet", () => send({ action: "answer", value: null }, t().unsure));
    if (b.kind === "choice") {
      box.append(el("div", { class: "choices" }, ...b.options.map(o => button(o.label, "choice", () => send({ action: "answer", value: o.key }, o.label))), skip));
    } else {
      const input = el("input", { inputMode: b.field === "days_to_marriage" ? "text" : "decimal", maxLength: 40, "aria-labelledby": `q${turnNo}` });
      const go = () => input.value.trim() && send({ action: "message", text: input.value }, input.value);
      input.addEventListener("keydown", e => { if (e.key === "Enter") go(); });
      box.append(el("div", { class: "number" }, input, button(t().next, "main", go)), skip);
    }
    box.append(...progress(b));
    return box;
  },
  also: b => b.schemes.length ? el("div", { class: "box also" }, el("p", { class: "small" }, t().also),
    el("div", { class: "actions" }, ...b.schemes.map(s => button(s.name, "link", () => send({ action: "about", scheme_id: s.id }, s.name))))) : null,
  answer: b => el("div", { class: "box answer" }, el("p", {}, b.text), ...(b.quote ? [el("h4", {}, t().quoteLang),
    b.quote.warning ? el("p", { class: "note" }, b.quote.warning) : "", el("blockquote", {}, b.quote.text, " ", source(b.quote))] : [])),
  about: b => {
    const u = t(), s = b.scheme, c = el("article", { class: "box" }, el("h3", {}, s.name));
    const benefit = el("p", {}, s.benefit), who = b.rules.length ? [el("h4", {}, u.rules), list(b.rules)] : [];
    const quotes = b.passages.length ? [el("h4", {}, u.quoteLang), ...b.passages.flatMap(p => [p.warning ? el("p", { class: "note" }, p.warning) : "", el("blockquote", {}, p.text, " ", source(p))])] : [];
    // The part that was asked about comes first.
    const order = { documents: [...papers(s), benefit, ...apply(s)], apply: [...apply(s), benefit, ...papers(s)], who: [...who, benefit, ...papers(s), ...apply(s)],
      benefit: [benefit, ...papers(s), ...apply(s)], other: [...quotes, el("h4", {}, u.about), benefit, ...apply(s)] };
    c.append(...order[b.aspect]);
    if (s.note) c.append(el("p", { class: "small" }, s.note));
    c.append(sources(s), el("div", { class: "actions" }, button(u.check, "main", () => send({ action: "check", scheme_id: s.id }, `${u.check}: ${s.name}`))));
    return c;
  },
  results: b => {
    const u = t(), out = el("section", { class: "stack" });
    if (b.eligible.length) out.append(b.single ? "" : el("h2", {}, u.yesH), ...b.eligible.map(s => card(s, "eligible")));
    if (b.more.length) out.append(b.single ? "" : el("h2", {}, u.moreH), ...b.more.map(s => card(s, "more")));
    if (!b.eligible.length && !b.more.length && !b.single) out.append(el("div", { class: "box" }, el("p", {}, u.nothing)));
    if (b.no.length) out.append(b.single ? card(b.no[0], "no") : el("details", {}, el("summary", {}, u.noH(b.no.length)), el("div", { class: "stack" }, ...b.no.map(s => card(s, "no")))));
    out.append(el("p", { class: "small" }, u.guide));
    out.append(el("div", { class: "actions" }, button(u.all, "link", () => { state.focus = []; send({ action: "continue" }, u.all); })));
    return out;
  },
};

function paint() {
  const u = t();
  document.documentElement.lang = state.lang;
  $("brand").textContent = u.brand; $("title").textContent = u.title; $("notice").textContent = u.notice; $("privacy").textContent = u.privacy;
  $("restart").textContent = u.restart; $("send").textContent = u.send; $("text").placeholder = u.placeholder; $("text-label").textContent = u.placeholder;
  $("known-help").textContent = u.knownHelp;
  document.querySelectorAll("[data-lang]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lang === state.lang));
}
function showFacts(facts) {
  if ($("known").hidden && facts.length) $("known").open = wide.matches;
  $("known").hidden = !facts.length;
  $("known-title").textContent = t().known(facts.length);
  $("facts").replaceChildren(...facts.map(f => {
    const x = button("×", "", () => { delete state.profile[f.field]; send({ action: state.focus.length ? "continue" : "situations" }, `${t().remove}: ${f.label}`); });
    x.setAttribute("aria-label", `${t().remove}: ${f.label}`);
    return el("li", {}, `${f.label}: ${f.value}`, x);
  }));
}

async function send(turn, shown) {
  if (busy) return;
  busy = true; turnNo += 1; $("send").disabled = true;
  const first = turnNo === 1 && !shown;
  document.body.classList.toggle("home", first);
  log.querySelectorAll(".turn").forEach(x => x.classList.add("old"));
  if (shown) log.append(el("div", { class: "me" }, shown));
  const wait = el("div", { class: "box small" }, t().wait);
  log.append(wait);
  if (!first) wait.scrollIntoView({ block: "end" });
  let reply;
  try {
    const r = await fetch("api/chat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...turn, state }) });
    reply = await r.json();
    if (!r.ok) throw Object.assign(new Error(), { shown: reply.error });
  } catch (e) {
    busy = false; $("send").disabled = false;
    wait.replaceWith(el("div", { class: "turn" }, el("div", { class: "box refusal" }, el("p", {}, e.shown || t().offline), button(t().tryAgain, "main", () => send(turn, null)))));
    if (first) turnNo = 0; else log.lastChild.scrollIntoView({ block: "start" });
    return;
  }
  state = reply.state; lastBlocks = reply.blocks;
  paint(); showFacts(reply.facts);
  const box = el("div", { class: "turn stack" }, ...reply.blocks.map(b => Object.hasOwn(draw, b.type) ? draw[b.type](b) : null).filter(Boolean));
  wait.replaceWith(box);
  if (first) scrollTo(0, 0); else (shown ? box.previousElementSibling : box).scrollIntoView({ block: "start" });
  busy = false; $("send").disabled = false;
}

$("form").addEventListener("submit", e => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (!text || busy) return;
  $("text").value = "";
  send({ action: "message", text }, text);
});
document.querySelectorAll("[data-lang]").forEach(b => b.addEventListener("click", () => {
  if (busy || state.lang === b.dataset.lang) return;
  state.lang = b.dataset.lang; paint();
  if (turnNo <= 1) return start();
  const about = lastBlocks.find(x => x.type === "about");
  send(about ? { action: "about", scheme_id: about.scheme.id } : { action: lastBlocks.some(x => x.type === "results") ? "results" : "continue" }, null);
}));
$("restart").addEventListener("click", () => { if (!busy) { state = fresh(state.lang); start(); } });
function start() { log.replaceChildren(); turnNo = 0; paint(); send({ action: "message", text: "" }, null); }
start();
