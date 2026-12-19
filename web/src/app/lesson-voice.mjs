export function lessonSpeechConfig(step) {
  if (!step || typeof step !== "object" || Array.isArray(step)) {
    throw new TypeError("A lesson step must be an object.");
  }
  const text = typeof step.say === "string"
    ? step.say.replace(/\r\n?/g, "\n").trim()
      .split("\n").map((line) => line.replace(/[ \t]+/g, " ").trim()).join("\n")
      .replace(/\n{3,}/g, "\n\n")
    : "";
  if (!text) throw new TypeError("A lesson step requires spoken text.");
  const draw = step.draw && typeof step.draw === "object" ? step.draw : {};
  const boardText = [draw.content, draw.expression]
    .find((value) => typeof value === "string" && value.trim())?.trim() || "";
  return {
    text,
    boardText,
    language: /[\u0980-\u09FF]/.test(text) ? "bn-BD" : "en-US",
  };
}


export function createLessonSpeechController(synthesis, createUtterance, callbacks = {}) {
  if (!synthesis || typeof synthesis.speak !== "function" || typeof synthesis.cancel !== "function") {
    throw new TypeError("A speech synthesis controller is required.");
  }
  if (typeof createUtterance !== "function") {
    throw new TypeError("An utterance factory is required.");
  }
  let activeUtterance = null;
  const onState = typeof callbacks.onState === "function" ? callbacks.onState : () => {};
  const onError = typeof callbacks.onError === "function" ? callbacks.onError : () => {};

  function stop() {
    synthesis.cancel();
    activeUtterance = null;
    onState("idle");
  }

  function speak(step) {
    const config = lessonSpeechConfig(step);
    stop();
    onError("");
    const utterance = createUtterance(config.text);
    utterance.lang = config.language;
    // Let the selected natural voice use its native speaking rhythm.
    // A forced 0.88 rate made explanations sound unnaturally slow.
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    const voices = typeof synthesis.getVoices === "function" ? synthesis.getVoices() : [];
    const locale = config.language.toLowerCase();
    const preferred = voices.find((voice) =>
      typeof voice.lang === "string" && voice.lang.toLowerCase() === locale
    ) || voices.find((voice) =>
      typeof voice.lang === "string" &&
      voice.lang.toLowerCase().startsWith(config.language.slice(0, 2))
    );
    if (preferred) utterance.voice = preferred;
    utterance.onstart = () => onState("speaking");
    utterance.onend = () => {
      if (activeUtterance !== utterance) return;
      activeUtterance = null;
      onState("idle");
    };
    utterance.onerror = (event = {}) => {
      if (activeUtterance !== utterance) return;
      activeUtterance = null;
      onState("idle");
      if (event.error !== "canceled" && event.error !== "interrupted") {
        onError("Voice playback চালানো যায়নি। আবার চেষ্টা করো।");
      }
    };
    activeUtterance = utterance;
    synthesis.speak(utterance);
    return config;
  }

  function pause() {
    if (!activeUtterance || !synthesis.speaking) return false;
    synthesis.pause();
    onState("paused");
    return true;
  }

  function resume() {
    if (!activeUtterance || !synthesis.paused) return false;
    synthesis.resume();
    onState("speaking");
    return true;
  }

  return Object.freeze({ speak, pause, resume, stop, dispose: stop });
}
