// Run with: node --test tests/voice.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";

const code = readFileSync(new URL("../scheme_assistant/static/voice.js", import.meta.url), "utf8");

function browser(voices = []) {
  const made = [], spoken = [];
  class Recognition {
    constructor() { made.push(this); }
    start() {}
    stop() { this.stopped = true; }
    abort() { this.onerror({ error: "aborted" }); this.onend(); }
  }
  class SpeechSynthesisUtterance { constructor(text) { this.text = text; } }
  const window = { webkitSpeechRecognition: Recognition, SpeechSynthesisUtterance, speechSynthesis: { getVoices: () => voices, speak: u => spoken.push(u), cancel() {}, addEventListener() {} } };
  const Voice = vm.runInNewContext(`${code};Voice`, { window, SpeechSynthesisUtterance, navigator: {}, setTimeout, clearTimeout, Date });
  return { Voice, made, spoken };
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

test("a voice on the device is preferred to an online one", async () => {
  const { Voice, spoken } = browser([voice("ta-IN", false), voice("ta_LK"), voice("en-US")]);
  assert.equal(Voice.onlineVoice("ta"), false);
  Voice.speak("வணக்கம்.", "ta", () => {});
  await null;
  assert.equal(spoken[0].voice.lang, "ta_LK");
  assert.equal(browser([voice("en-US")]).Voice.hasVoice("ta"), false);
  assert.equal(browser([voice("ta-IN", false)]).Voice.onlineVoice("ta"), true);
});

test("long text is split without losing words or breaking decimals", () => {
  const { Voice } = browser(), text = "You own 2.5 acres. " + "word ".repeat(80).trim();
  const parts = plain(Voice.pieces(text));
  assert.equal(parts[0], "You own 2.5 acres");
  assert.ok(parts.every(p => p.length <= 150));
  assert.equal(parts.join(" "), text.replace("acres.", "acres"));
});

test("rupee amounts are said as words", () => {
  const { Voice } = browser();
  assert.equal(Voice.sayable("₹1,200 a month", "en"), "1,200 rupees a month");
  assert.equal(Voice.sayable("₹2.5 lakh a year", "en"), "2.5 lakh rupees a year");
  assert.equal(Voice.sayable("Rs 1,200 a month, Rs.500 more", "en"), "1,200 rupees a month, 500 rupees more");
  assert.equal(Voice.sayable("மாதம் ரூ.1,200.", "ta"), "மாதம் 1,200 ரூபாய்.");
  assert.equal(Voice.sayable("ரூ.2.5 லட்சம் அல்லது", "ta"), "2.5 லட்சம் அல்லது");
  assert.equal(Voice.sayable("மாதம் ₹1,200.", "ta"), "மாதம் 1,200 ரூபாய்.");
  assert.equal(Voice.sayable("₹2 லட்சத்துக்குள்", "ta"), "2 லட்சத்துக்குள்");
});

test("a voice that skips the Tamil words is noticed, and a real one is not", async () => {
  for (const [ms, want] of [[300, "unread"], [2500, undefined]]) {
    const { Voice, spoken } = browser([voice("ta-IN")]), ends = [];
    const now = Date.now;
    await Voice.speak("நீங்கள் எந்த ஊரில் வசிக்கிறீர்கள்?", "ta", why => ends.push(why));
    spoken[0].onstart();
    Date.now = () => now() + ms;
    spoken[0].onend();
    Date.now = now;
    assert.deepEqual(ends, [want]);
  }
});

test("without a Tamil voice nothing is read", async () => {
  const { Voice, spoken } = browser([voice("en-US")]), ends = [];
  await Voice.speak("வணக்கம்", "ta", why => ends.push(why));
  assert.deepEqual([spoken.length, ends], [0, ["unread"]]);
});
