import test from "node:test";
import assert from "node:assert/strict";
import { lessonSpeechConfig } from "../src/app/lesson-voice.mjs";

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
