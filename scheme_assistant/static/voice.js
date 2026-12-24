"use strict";
// Speaking and listening, with the speech features the browser already has. Nothing is recorded here, and no sound
// goes to our server. A browser may send the sound to its own maker, so app.js asks before the first use.
const Voice = (() => {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  const synth = window.SpeechSynthesisUtterance && window.speechSynthesis;
  const TAG = { en: "en-IN", ta: "ta-IN" };
  const ERRORS = { "not-allowed": "blocked", "service-not-allowed": "blocked", "audio-capture": "blocked", network: "network", "language-not-supported": "network", "no-speech": "silent" };

  // Listening
  let current = null;
  const local = {};  // languages the browser can turn into words without sending the sound away
  if (Recognition && Recognition.available) {
    for (const lang of Object.keys(TAG)) {
      Promise.resolve().then(() => Recognition.available({ langs: [TAG[lang]], processLocally: true })).then(x => { local[lang] = x === "available"; }, () => {});
    }
  }

  // Some phones repeat the earlier words in each later result, others send only the new ones.
  function heard(results) {
    let text = "";
    for (const r of Array.from(results)) {
      const part = r[0].transcript.trim();
      text = part.startsWith(text) ? part : `${text} ${part}`;
    }
    return text;
  }

  // onEnd(text, problem) runs once. Some browsers never mark a result as final, so the last words heard are used.
  function listen(lang, onText, onEnd) {
    cancel();
    const rec = new Recognition(), me = { rec };
    let text = "", problem = null;
    me.end = (said, why) => { if (current === me) { current = null; clearTimeout(me.timer); onEnd(said, why); } };
    rec.lang = TAG[lang];
    rec.interimResults = true;
    if (local[lang]) rec.processLocally = true;
    rec.onresult = e => { if (current === me) onText(text = heard(e.results)); };
    rec.onerror = e => { problem = e.error === "aborted" ? null : ERRORS[e.error] || "failed"; };
    rec.onend = () => me.end(text, problem || (text ? null : "silent"));
    me.finish = () => { rec.stop(); me.timer = setTimeout(rec.onend, 3000); };
    current = me;
    try { rec.start(); } catch (_) { me.end("", "failed"); }
  }
  function cancel() {
    if (!current) return;
    const { rec, end } = current;
    end("", null);
    rec.abort();
  }

  // Reading aloud
  let playing = null, unlocked = false;
  const voices = () => (synth ? synth.getVoices() : []);
  if (synth) voices();  // the first call only starts loading the list in some browsers

  function voiceFor(lang) {
    const score = v => (v.localService ? 4 : 0) + (v.lang.replace("_", "-") === TAG[lang] ? 2 : 0) + (v.default ? 1 : 0);
    return voices().filter(v => v.lang.toLowerCase().split(/[-_]/)[0].slice(0, 2) === lang).sort((a, b) => score(b) - score(a))[0];
  }

  // Long pieces are cut off by some voices, so each sentence is spoken separately.
  function pieces(text, limit = 150) {
    const out = [];
    for (const sentence of text.replace(/([.?!;:])\s+/g, "$1\n").split("\n")) {
      let line = "";
      for (const word of sentence.split(/\s+/).filter(Boolean)) {
        if (line && line.length + word.length >= limit) { out.push(line); line = ""; }
        line += (line ? " " : "") + word;
      }
      if (line) out.push(line);
    }
    return out.map(p => p.replace(/\.$/, ""));  // each piece ends in a pause anyway, and a voice may say "dot"
  }
  function sayable(text, lang) {
    return text.replace(/(?:₹|\bRs\.?|ரூ\.?)\s?(\d[\d,.]*\d|\d)(\s*(?:lakh|crore|thousand|லட்ச|இலட்ச|கோடி|ஆயிர))?/g, (_, n, unit) =>
      lang === "ta" ? (unit ? n + unit : `${n} ரூபாய்`) : `${n}${unit || ""} rupees`)
      .replace(/\bType 0\b/g, "Say 0")
      .replace(/ \/ /g, lang === "ta" ? " அல்லது " : " or ")
      .replace(/https?:\/\/(www\.)?/g, "");
  }

  // Some browsers fill the list of voices late. Without it, a voice for another language may be used.
  function voicesReady() {
    if (voices().length) return Promise.resolve();
    return new Promise(done => { synth.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 1500); });
  }

  // onEnd("unread") means that the voice skipped the words. An English voice given Tamil says only "dot" and
  // finishes at once; a Tamil voice needs about 70 ms for each letter.
  async function speak(text, lang, onEnd) {
    stop();
    const me = playing = { onEnd, parts: [] };
    await voicesReady();
    if (playing !== me) return;
    const voice = voiceFor(lang), last = why => { if (playing === me) { playing = null; onEnd(why); } };
    if (!voice && voices().length) return last("unread");
    me.parts = pieces(sayable(text, lang)).map((p, i, all) => {  // kept in a list, or some browsers drop them halfway
      const u = new SpeechSynthesisUtterance(p);
      u.lang = TAG[lang];
      if (voice) u.voice = voice;
      u.rate = 0.95;
      let began = 0;
      u.onstart = () => { began = Date.now(); };
      u.onerror = () => last();
      u.onend = () => {
        if (playing !== me) return;
        const letters = (p.match(/[\u0b80-\u0bff]/g) || []).length;
        if (letters >= 15 && Date.now() - began < letters * 25) { last("unread"); synth.cancel(); } else if (i === all.length - 1) last();
      };
      return u;
    });
    if (!me.parts.length) return last();
    me.parts.forEach(u => synth.speak(u));
  }
  function stop() {
    if (!playing) return;
    const { onEnd } = playing;
    playing = null;
    synth.cancel();
    onEnd();
  }
  // Safari speaks later only if it has spoken once during a tap.
  function unlock() {
    if (unlocked || !synth || !/^Apple/.test(navigator.vendor || "")) return;
    unlocked = true;
    const u = new SpeechSynthesisUtterance(" ");
    u.volume = 0;
    synth.speak(u);
  }

  return {
    canListen: Boolean(Recognition), canSpeak: Boolean(synth),
    listening: () => Boolean(current), staysHere: lang => Boolean(local[lang]),
    // An empty list means the browser doesn't say, so it is worth trying.
    hasVoice: lang => !voices().length || Boolean(voiceFor(lang)),
    onlineVoice: lang => { const v = voiceFor(lang); return Boolean(v) && !v.localService; },
    listen, cancel, finish: () => current && current.finish(), speak, stop, unlock, pieces, sayable,
  };
})();
