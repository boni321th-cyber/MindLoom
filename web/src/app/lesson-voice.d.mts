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
