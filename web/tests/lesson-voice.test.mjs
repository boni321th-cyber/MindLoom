import test from "node:test";
import assert from "node:assert/strict";
import { createLessonSpeechController, lessonSpeechConfig } from "../src/app/lesson-voice.mjs";

test("Bengali narration and board content remain paired", () => {
  assert.deepEqual(lessonSpeechConfig({
    say: "  প্রথমে কারণটি বুঝি।  ",
    draw: { content: "x + 2 = 5" },
  }), {
    text: "প্রথমে কারণটি বুঝি।",
    boardText: "x + 2 = 5",
    language: "bn-BD",
  });
});

test("English narration selects an English browser locale", () => {
  assert.deepEqual(lessonSpeechConfig({
    say: "First compare both sides.",
    draw: { expression: "a = b" },
  }), {
    text: "First compare both sides.",
    boardText: "a = b",
    language: "en-US",
  });
});

test("speech text whitespace is normalized without changing board math", () => {
  const result = lessonSpeechConfig({
    say: "  Explain   the   result. ",
    draw: { content: "  ∑ xᵢ = 10  " },
  });
  assert.equal(result.text, "Explain the result.");
  assert.equal(result.boardText, "∑ xᵢ = 10");
});

test("missing board text is safe but missing speech is rejected", () => {
  assert.equal(lessonSpeechConfig({ say: "A spoken explanation." }).boardText, "");
  assert.throws(() => lessonSpeechConfig({ say: "  " }), /spoken text/);
  assert.throws(() => lessonSpeechConfig(null), /object/);
});

function fakeSpeechEnvironment() {
  const utterances = [];
  const voices = [{ name: "Bangla voice", lang: "bn-BD" }, { name: "English voice", lang: "en-US" }];
  const synthesis = {
    speaking: false,
    paused: false,
    cancel() { this.speaking = false; this.paused = false; },
    speak(utterance) { utterances.push(utterance); this.speaking = true; this.paused = false; utterance.onstart?.(); },
    pause() { this.paused = true; },
    resume() { this.paused = false; },
    getVoices() { return voices; },
  };
  return { synthesis, utterances };
}

test("speech controller starts Bengali narration with matching voice", () => {
  const { synthesis, utterances } = fakeSpeechEnvironment();
  const states = [];
  const controller = createLessonSpeechController(
    synthesis, (text) => ({ text }), { onState: (state) => states.push(state) },
  );
  controller.speak({ say: "এবার সূত্রটি দেখি।", draw: { content: "a² + b²" } });
  assert.equal(utterances[0].lang, "bn-BD");
  assert.equal(utterances[0].voice.name, "Bangla voice");
  assert.equal(utterances[0].text, "এবার সূত্রটি দেখি।");
  assert.deepEqual(states, ["idle", "speaking"]);
});

test("speech controller pauses, resumes and stops the active utterance", () => {
  const { synthesis, utterances } = fakeSpeechEnvironment();
  const states = [];
  const controller = createLessonSpeechController(
    synthesis, (text) => ({ text }), { onState: (state) => states.push(state) },
  );
  controller.speak({ say: "Read this step." });
  assert.equal(controller.pause(), true);
  assert.equal(synthesis.paused, true);
  assert.equal(controller.resume(), true);
  assert.equal(synthesis.paused, false);
  controller.stop();
  assert.equal(synthesis.speaking, false);
  assert.equal(controller.pause(), false);
  assert.deepEqual(states, ["idle", "speaking", "paused", "speaking", "idle"]);
  assert.equal(utterances.length, 1);
});

test("speech controller reports runtime errors but suppresses cancellation errors", () => {
  const { synthesis, utterances } = fakeSpeechEnvironment();
  const errors = [];
  const states = [];
  const controller = createLessonSpeechController(
    synthesis, (text) => ({ text }), {
      onState: (state) => states.push(state),
      onError: (message) => errors.push(message),
    },
  );
  controller.speak({ say: "Hello." });
  utterances[0].onerror({ error: "network" });
  assert.match(errors.at(-1), /Voice playback/);
  controller.speak({ say: "Again." });
  utterances[1].onerror({ error: "canceled" });
  assert.equal(errors.at(-1), "");
  assert.equal(states.at(-1), "idle");
});

test("speech controller marks naturally completed audio as idle", () => {
  const { synthesis, utterances } = fakeSpeechEnvironment();
  const states = [];
  const controller = createLessonSpeechController(
    synthesis, (text) => ({ text }), { onState: (state) => states.push(state) },
  );
  controller.speak({ say: "A complete sentence." });
  utterances[0].onend();
  assert.equal(states.at(-1), "idle");
  assert.equal(controller.pause(), false);
});

test("late events from a canceled step cannot change the newer step state", () => {
  const { synthesis, utterances } = fakeSpeechEnvironment();
  const states = [];
  const errors = [];
  const controller = createLessonSpeechController(
    synthesis, (text) => ({ text }), {
      onState: (state) => states.push(state),
      onError: (message) => errors.push(message),
    },
  );
  controller.speak({ say: "First step." });
  controller.speak({ say: "Second step." });
  const stateCount = states.length;
  utterances[0].onend();
  utterances[0].onerror({ error: "network" });
  assert.equal(states.length, stateCount);
  assert.equal(states.at(-1), "speaking");
  assert.equal(errors.at(-1), "");
});

