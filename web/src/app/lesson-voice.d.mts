export type LessonSpeechStep = {
  say: string;
  draw?: { content?: string; expression?: string; [key: string]: unknown };
};
export type LessonSpeechConfig = {
  text: string;
  boardText: string;
  language: "bn-BD" | "en-US";
};
export function lessonSpeechConfig(step: LessonSpeechStep): LessonSpeechConfig;

export type LessonVoiceState = "idle" | "speaking" | "paused";
export type LessonSpeechCallbacks = {
  onState?: (state: LessonVoiceState) => void;
  onError?: (message: string) => void;
};
export type LessonSpeechController = {
  speak: (step: LessonSpeechStep) => LessonSpeechConfig;
  pause: () => boolean;
  resume: () => boolean;
  stop: () => void;
  dispose: () => void;
};
export function createLessonSpeechController(
  synthesis: SpeechSynthesis,
  createUtterance: (text: string) => SpeechSynthesisUtterance,
  callbacks?: LessonSpeechCallbacks,
): LessonSpeechController;
