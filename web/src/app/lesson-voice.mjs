export function lessonSpeechConfig(step) {
  if (!step || typeof step !== "object" || Array.isArray(step)) {
    throw new TypeError("A lesson step must be an object.");
  }
  const text = typeof step.say === "string" ? step.say.trim().replace(/\\s+/g, " ") : "";
  if (!text) throw new TypeError("A lesson step requires spoken text.");
  const draw = step.draw && typeof step.draw === "object" ? step.draw : {};
  const boardText = [draw.content, draw.expression]
    .find((value) => typeof value === "string" && value.trim())?.trim() || "";
  return {
    text,
    boardText,
    language: /[\\u0980-\\u09FF]/.test(text) ? "bn-BD" : "en-US",
  };
}
