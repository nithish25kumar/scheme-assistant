"use strict";
// Speaking and listening, with the speech features the browser already has, and recordings for Tamil replies. Nothing is recorded here, and no sound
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

  // scripts/tamil_lines.py splits in the same way, because a recording is found by its exact words.
  function sentences(text) {
    return text.replace(/([.?!;:])\s+/g, "$1\n").split("\n").map(x => x.replace(/\s+/g, " ").trim().replace(/\.$/, "")).filter(Boolean);
  }
  // Long pieces are cut off by some voices, so each sentence is spoken separately.
  function pieces(text, limit = 150) {
    const out = [];
    for (const sentence of sentences(text)) {
      let line = "";
      for (const word of sentence.split(/\s+/).filter(Boolean)) {
        if (line && line.length + word.length >= limit) { out.push(line); line = ""; }
        line += (line ? " " : "") + word;
      }
      if (line) out.push(line);
    }
    return out;
  }
  function sayable(text) {
    return text.replace(/(?:₹|\bRs\.?)\s?(\d[\d,.]*\d|\d)(\s*(?:lakh|crore|thousand))?/g, (_, n, unit) => `${n}${unit || ""} rupees`)
      .replace(/\bType 0\b/g, "Say 0")
      .replace(/ \/ /g, " or ")
      .replace(/https?:\/\/(www\.)?/g, "");
  }

  // Some browsers fill the list of voices late. Without it, a voice for another language may be used.
  function voicesReady() {
    if (voices().length) return Promise.resolve();
    return new Promise(done => { synth.addEventListener("voiceschanged", done, { once: true }); setTimeout(done, 1500); });
  }
  // Tamil voices are missing or broken on many devices, so every Tamil sentence is a recording on our own site.
  let player = null, clips = null;
  const recorded = () => clips = clips || fetch("tamil/clips.json").then(r => { if (!r.ok) throw new Error(); return r.json(); }).catch(e => { clips = null; throw e; });
  async function playClips(text, alive, last) {
    let files;
    try { files = await recorded(); } catch (_) { return last("offline"); }
    const queue = sentences(text).map(x => files[x]).filter(Boolean).map(x => `tamil/${x}.mp3`);
    const next = () => {
      if (!alive()) return;
      if (!queue.length) return last();
      player.src = queue.shift();
      if (queue.length) new Audio(queue[0]).preload = "auto";  // so that there is no gap between sentences
      player.play().catch(() => alive() && last("offline"));
    };
    if (!alive()) return;
    player = player || new Audio();
    player.onended = next;
    next();
  }
  async function useDeviceVoice(text, lang, me, last) {
    await voicesReady();
    if (playing !== me) return;
    const voice = voiceFor(lang);
    me.parts = pieces(sayable(text)).map(p => {  // kept in a list, or some browsers drop them halfway
      const u = new SpeechSynthesisUtterance(p);
      u.lang = TAG[lang];
      if (voice) u.voice = voice;
      u.rate = 0.95;
      u.onerror = () => last();
      return u;
    });
    if (!me.parts.length) return last();
    me.parts[me.parts.length - 1].onend = () => last();
    me.parts.forEach(u => synth.speak(u));
  }

  // onEnd(problem) runs once.
  function speak(text, lang, onEnd) {
    stop();
    const me = playing = { onEnd, parts: [] }, last = why => { if (playing === me) { playing = null; onEnd(why); } };
    return lang === "ta" ? playClips(text, () => playing === me, last) : useDeviceVoice(text, lang, me, last);
  }
  function stop() {
    if (!playing) return;
    const { onEnd } = playing;
    playing = null;
    if (player) player.pause();
    if (synth) synth.cancel();
    onEnd();
  }
  // Safari speaks or plays later only if it has done so once during a tap.
  function unlock() {
    if (unlocked || !/^Apple/.test(navigator.vendor || "")) return;
    unlocked = true;
    player = new Audio("tamil/silence.mp3");
    player.play().catch(() => {});
    if (!synth) return;
    const u = new SpeechSynthesisUtterance(" ");
    u.volume = 0;
    synth.speak(u);
  }

  return {
    canListen: Boolean(Recognition), canSpeak: lang => lang === "ta" || Boolean(synth),
    listening: () => Boolean(current), staysHere: lang => Boolean(local[lang]),
    // An empty list means the browser doesn't say, so it is worth trying.
    hasVoice: lang => lang === "ta" || !voices().length || Boolean(voiceFor(lang)),
    onlineVoice: lang => { const v = lang !== "ta" && voiceFor(lang); return Boolean(v) && !v.localService; },
    listen, cancel, finish: () => current && current.finish(), speak, stop, unlock, pieces, sayable, sentences,
  };
})();
