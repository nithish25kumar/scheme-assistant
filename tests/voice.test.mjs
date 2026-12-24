// Run with: node --test tests/voice.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const code = readFileSync(new URL("../scheme_assistant/static/voice.js", import.meta.url), "utf8");

function browser({ voices = [], clips } = {}) {
  const made = [], spoken = [], played = [], players = [];
  class Recognition {
    constructor() { made.push(this); }
    start() {}
    stop() { this.stopped = true; }
    abort() { this.onerror({ error: "aborted" }); this.onend(); }
  }
  class SpeechSynthesisUtterance { constructor(text) { this.text = text; } }
  class Audio {
    constructor() { players.push(this); }
    play() { played.push(this.src); return Promise.resolve(); }
    pause() {}
  }
  const fetch = async () => ({ ok: Boolean(clips), json: async () => clips });
  const window = { webkitSpeechRecognition: Recognition, SpeechSynthesisUtterance, speechSynthesis: { getVoices: () => voices, speak: u => spoken.push(u), cancel() {}, addEventListener() {} } };
  const Voice = vm.runInNewContext(`${code};Voice`, { window, SpeechSynthesisUtterance, navigator: {}, setTimeout, clearTimeout, Audio, fetch });
  return { Voice, made, spoken, played, players };
}
const results = (...texts) => ({ results: texts.map(transcript => [{ transcript }]) });
const voice = (lang, localService = true) => ({ lang, localService, default: false });
const plain = x => JSON.parse(JSON.stringify(x));

test("the last words heard are used even if none are marked final", () => {
  const { Voice, made } = browser(), ends = [];
  Voice.listen("ta", () => {}, (...x) => ends.push(x));
  assert.equal(made[0].lang, "ta-IN");
  made[0].onresult(results("எனக்கு 65"));
  made[0].onresult(results("எனக்கு 65 வயசு"));
  made[0].onend();
  assert.deepEqual(ends, [["எனக்கு 65 வயசு", null]]);
  assert.equal(Voice.listening(), false);
});

test("results that repeat earlier words are not doubled", () => {
  const { Voice, made } = browser();
  let text;
  Voice.listen("en", x => { text = x; }, () => {});
  made[0].onresult(results("I am", "I am a farmer"));
  assert.equal(text, "I am a farmer");
  made[0].onresult(results("I am a farmer", " with two acres"));
  assert.equal(text, "I am a farmer with two acres");
});

test("cancelling returns no words, once", () => {
  const { Voice, made } = browser(), ends = [];
  Voice.listen("en", () => {}, (...x) => ends.push(x));
  made[0].onresult(results("something private"));
  Voice.cancel();
  assert.deepEqual(ends, [["", null]]);
});

test("problems are named", () => {
  for (const [error, name] of [["not-allowed", "blocked"], ["network", "network"], ["no-speech", "silent"], ["odd", "failed"]]) {
    const { Voice, made } = browser();
    let got;
    Voice.listen("en", () => {}, (_, problem) => { got = problem; });
    made[0].onerror({ error });
    made[0].onend();
    assert.equal(got, name);
  }
});

test("an English voice on the device is preferred to an online one", async () => {
  const { Voice, spoken } = browser({ voices: [voice("en-IN", false), voice("en_GB"), voice("ta-IN")] });
  assert.equal(Voice.onlineVoice("en"), false);
  await Voice.speak("Hello.", "en", () => {});
  assert.equal(spoken[0].voice.lang, "en_GB");
  assert.equal(browser({ voices: [voice("ta-IN")] }).Voice.hasVoice("en"), false);
  assert.equal(browser({ voices: [voice("en-IN", false)] }).Voice.onlineVoice("en"), true);
});

test("Tamil replies are recordings, played in order, whatever voices the device has", async () => {
  const { Voice, spoken, played, players } = browser({ clips: { "உங்கள் வயது என்ன?": "a", "ஆம்": "b" } }), ends = [];
  assert.equal(Voice.hasVoice("ta"), true);
  assert.equal(Voice.canSpeak("ta"), true);
  await Voice.speak("உங்கள் வயது என்ன?\nஆம்.\nபதிவு இல்லாத வரி", "ta", why => ends.push(why));
  players[0].onended();
  players[0].onended();
  assert.deepEqual(played, ["tamil/a.mp3", "tamil/b.mp3"]);
  assert.deepEqual([ends, spoken], [[undefined], []]);
});

test("stopping ends the recordings, and a failed download is named", async () => {
  const { Voice, played, players } = browser({ clips: { "ஆம்": "b", "இல்லை": "c" } }), ends = [];
  await Voice.speak("ஆம்\nஇல்லை", "ta", why => ends.push(why));
  Voice.stop();
  players[0].onended();
  assert.deepEqual([played, ends], [["tamil/b.mp3"], [undefined]]);
  const broken = browser(), why = [];
  await broken.Voice.speak("ஆம்", "ta", x => why.push(x));
  assert.deepEqual(why, ["offline"]);
});

test("text is split into sentences without breaking decimals or losing words", () => {
  const { Voice } = browser(), text = "You own 2.5 acres. " + "word ".repeat(80).trim();
  const parts = plain(Voice.pieces(text));
  assert.equal(parts[0], "You own 2.5 acres");
  assert.ok(parts.every(p => p.length <= 150));
  assert.equal(parts.join(" "), text.replace("acres.", "acres"));
  assert.deepEqual(plain(Voice.sentences("மாதம் ரூ.1,200.\nமுதல்:  இரண்டு; மூன்று?")), ["மாதம் ரூ.1,200", "முதல்:", "இரண்டு;", "மூன்று?"]);
});

test("rupee amounts are said as words", () => {
  const { Voice } = browser();
  assert.equal(Voice.sayable("₹1,200 a month"), "1,200 rupees a month");
  assert.equal(Voice.sayable("₹2.5 lakh a year"), "2.5 lakh rupees a year");
  assert.equal(Voice.sayable("Rs 1,200 a month, Rs.500 more"), "1,200 rupees a month, 500 rupees more");
});
