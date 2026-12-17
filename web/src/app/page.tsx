"use client";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { lessonSpeechConfig } from "./lesson-voice.mjs";

type Step = { say: string; draw?: { type?: string; content?: string; expression?: string } };
type Result = { ok: boolean; error?: string; detail?: string; lesson?: { title?: string; steps: Step[] }; route?: { subject?: string; level?: string } };
type VoiceState = "idle" | "speaking" | "paused";
const API = process.env.NEXT_PUBLIC_MINDLOOM_API_URL || "";

export default function Home() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<Result | null>(null);
  const [step, setStep] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [voiceState, setVoiceState] = useState<VoiceState>("idle");
  const [voiceError, setVoiceError] = useState("");
  const current = result?.lesson?.steps?.[step];
  const count = result?.lesson?.steps?.length || 0;
  const progress = useMemo(() => count ? Math.round((step + 1) / count * 100) : 0, [step, count]);

  function stopSpeech() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
    setVoiceState("idle");
  }

  useEffect(() => () => {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  }, []);

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!question.trim() || busy) return;
    stopSpeech();
    setVoiceError("");
    setBusy(true);
    setError("");
    setResult(null);
    setStep(0);
    try {
      const response = await fetch(API + "/api/lesson", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: question.trim() }),
      });
      const data = await response.json();
      if (!response.ok || !data.ok) throw new Error(data.detail || data.error || "পাঠ তৈরি করা যায়নি।");
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "সংযোগ করা যায়নি।");
    } finally {
      setBusy(false);
    }
  }

  function speak() {
    if (!current) return;
    if (typeof window === "undefined" || !("speechSynthesis" in window) || typeof SpeechSynthesisUtterance === "undefined") {
      setVoiceError("এই browser-এ speech playback সমর্থিত নয়।");
      return;
    }
    try {
      const config = lessonSpeechConfig(current);
      window.speechSynthesis.cancel();
      setVoiceError("");
      const utterance = new SpeechSynthesisUtterance(config.text);
      utterance.lang = config.language;
      utterance.rate = 0.88;
      const preferredVoice = window.speechSynthesis.getVoices()
        .find((voice) => voice.lang.toLowerCase().startsWith(config.language.slice(0, 2)));
      if (preferredVoice) utterance.voice = preferredVoice;
      utterance.onstart = () => setVoiceState("speaking");
      utterance.onend = () => setVoiceState("idle");
      utterance.onerror = (event) => {
        setVoiceState("idle");
        if (event.error !== "canceled" && event.error !== "interrupted") {
          setVoiceError("Voice playback চালানো যায়নি। আবার চেষ্টা করো।");
        }
      };
      window.speechSynthesis.speak(utterance);
    } catch (err) {
      setVoiceState("idle");
      setVoiceError(err instanceof Error ? err.message : "Voice playback চালানো যায়নি।");
    }
  }

  function togglePause() {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
    if (voiceState === "speaking") {
      window.speechSynthesis.pause();
      setVoiceState("paused");
    } else if (voiceState === "paused") {
      window.speechSynthesis.resume();
      setVoiceState("speaking");
    }
  }

  function changeStep(next: number) {
    stopSpeech();
    setVoiceError("");
    setStep(next);
  }

  return <main className="shell">
    <div className="brand">MindLoom</div>
    <section className="hero">
      <h1>যেকোনো প্রশ্ন থেকে শেখা শুরু করো।</h1>
      <p>তোমার প্রশ্ন বুঝে বিষয়, শেখার স্তর ও ব্যাখ্যার ধাপ তৈরি করবে MindLoom।</p>
    </section>
    <form className="panel" onSubmit={submit}>
      <label htmlFor="question"><strong>তোমার প্রশ্ন</strong></label>
      <p className="muted">গণিত, বিজ্ঞান, ভাষা, সাধারণ জ্ঞান—যা জানতে চাও লিখো।</p>
      <textarea id="question" maxLength={6000} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="যেমন: সালোকসংশ্লেষণ কীভাবে ঘটে? অথবা 2x² − 5x + 2 = 0 সমাধান করো।" />
      <div className="actions">
        <button className="primary" type="submit" disabled={busy || !question.trim()}>{busy ? "প্রশ্ন বিশ্লেষণ হচ্ছে…" : "শেখা শুরু করো"}</button>
        <span className="muted">{question.length}/6000</span>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
    </form>
    {result?.lesson && current && <section className="lesson" aria-live="polite">
      <p className="muted">{result.route?.subject || "general"} · {result.route?.level || "beginner"} · {step + 1}/{count}</p>
      <h2>{result.lesson.title || "তোমার পাঠ"}</h2>
      <div className="step">
        <p>{current.say}</p>
        <div className="board">{current.draw?.content || current.draw?.expression || ""}</div>
      </div>
      <div className="stepnav">
        <button className="secondary" onClick={() => changeStep(Math.max(0, step - 1))} disabled={step === 0}>আগের ধাপ</button>
        <span className="muted">{progress}% সম্পন্ন</span>
        <button className="secondary" onClick={() => changeStep(Math.min(count - 1, step + 1))} disabled={step >= count - 1}>পরের ধাপ</button>
      </div>
      <div className="actions">
        <button className="secondary" onClick={speak}>এই ধাপ শুনুন</button>
        <button className="secondary" onClick={togglePause} disabled={voiceState === "idle"}>{voiceState === "paused" ? "চালিয়ে যাও" : "বিরতি"}</button>
        <button className="secondary" onClick={stopSpeech} disabled={voiceState === "idle"}>বন্ধ</button>
        <button className="secondary" onClick={() => changeStep(0)}>আবার শুরু</button>
        <span className="muted" role="status" aria-live="polite">{voiceState === "speaking" ? "শোনা হচ্ছে…" : voiceState === "paused" ? "বিরতিতে আছে" : "Voice বন্ধ"}</span>
      </div>
      {voiceError && <p className="error" role="alert">{voiceError}</p>}
    </section>}
  </main>;
}
