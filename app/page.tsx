"use client";

import { FormEvent, useEffect, useMemo, useRef, useState } from "react";

type Step = {
  say: string;
  draw: { type?: string; content?: string; expression?: string };
};
type LessonResult = {
  ok: boolean;
  error?: string;
  detail?: string;
  lesson?: { title?: string; steps: Step[] };
  route?: { subject?: string; level?: string; language?: string };
};
type ChatMessage = { role: "user" | "assistant"; text: string };

function stepText(step?: Step) {
  return step?.draw?.content || step?.draw?.expression || "";
}
function voiceLanguage(text: string) {
  return /[\u0980-\u09FF]/.test(text) ? "bn-BD" : "en-US";
}

export default function Home() {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<LessonResult | null>(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [messages, setMessages] = useState<ChatMessage[]>([
    { role: "assistant", text: "স্বাগতম! বাম পাশে প্রশ্ন লিখুন। ডান পাশের বোর্ডে ধাপে ধাপে লেখা দেখাব এবং ভয়েসে বুঝিয়ে বলব।" },
  ]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [teaching, setTeaching] = useState(false);
  const [revealed, setRevealed] = useState(0);
  const [voiceError, setVoiceError] = useState("");
  const speechRef = useRef<SpeechSynthesisUtterance | null>(null);
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  const steps = result?.lesson?.steps ?? [];
  const current = steps[stepIndex];
  const boardText = stepText(current);
  const progress = useMemo(
    () => (steps.length ? Math.round(((stepIndex + 1) / steps.length) * 100) : 0),
    [stepIndex, steps.length],
  );

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  useEffect(() => {
    if (!teaching || !current || typeof window === "undefined") return;
    if (!("speechSynthesis" in window)) {
      setVoiceError("এই ডিভাইসের ব্রাউজারে speech synthesis নেই। বোর্ডের লেখা দেখানো হবে, তবে ভয়েস চালানো যাবে না।");
      setRevealed(stepText(current).length);
      setTeaching(false);
      return;
    }

    const text = current.say;
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = voiceLanguage(text);
    utterance.rate = 0.88;
    speechRef.current = utterance;
    setVoiceError("");
    setRevealed(0);

    const total = stepText(current).length;
    const estimatedMs = Math.max(1800, text.length * 78);
    const startedAt = Date.now();
    const timer = window.setInterval(() => {
      const ratio = Math.min(1, (Date.now() - startedAt) / estimatedMs);
      setRevealed(Math.min(total, Math.ceil(total * ratio)));
    }, 45);

    utterance.onboundary = (event) => {
      if (text.length > 0 && total > 0 && typeof event.charIndex === "number") {
        const ratio = Math.min(1, event.charIndex / text.length);
        setRevealed((previous) => Math.max(previous, Math.ceil(total * ratio)));
      }
    };
    utterance.onend = () => {
      window.clearInterval(timer);
      setRevealed(total);
      if (stepIndex < steps.length - 1) {
        window.setTimeout(() => setStepIndex((value) => value + 1), 650);
      } else {
        setTeaching(false);
      }
    };
    utterance.onerror = () => {
      window.clearInterval(timer);
      setTeaching(false);
      setVoiceError("এই ব্রাউজারে ভয়েস চালানো যায়নি। বোর্ডের লেখা দেখা যাবে; আবার Play চাপুন বা ডিভাইসের speech settings পরীক্ষা করুন।");
    };

    window.speechSynthesis.speak(utterance);
    return () => {
      window.clearInterval(timer);
      window.speechSynthesis.cancel();
    };
  }, [teaching, stepIndex, result]); // Each step gets its own voice + handwriting timeline.

  function stopTeaching() {
    if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
    setTeaching(false);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const prompt = question.trim();
    if (!prompt || busy) return;
    stopTeaching();
    setBusy(true);
    setError("");
    setVoiceError("");
    setMessages((items) => [...items, { role: "user", text: prompt }]);
    setQuestion("");
    setResult(null);
    setStepIndex(0);
    setRevealed(0);
    try {
      const response = await fetch("/api/lesson", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: prompt }),
      });
      const data = (await response.json()) as LessonResult;
      if (!response.ok || !data.ok || !data.lesson) {
        throw new Error(data.detail || data.error || "পাঠ তৈরি করা যায়নি।");
      }
      setResult(data);
      setMessages((items) => [...items, { role: "assistant", text: data.lesson?.title || "আপনার পাঠ তৈরি হয়েছে। ডান পাশের বোর্ডে দেখুন।" }]);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : "সংযোগ করা যায়নি।";
      setError(message);
      setMessages((items) => [...items, { role: "assistant", text: "দুঃখিত, এই মুহূর্তে উত্তর তৈরি হয়নি। আবার চেষ্টা করুন।" }]);
    } finally {
      setBusy(false);
    }
  }

  function changeStep(next: number) {
    stopTeaching();
    const safe = Math.max(0, Math.min(steps.length - 1, next));
    setStepIndex(safe);
    setRevealed(0);
  }

  const visibleBoard = teaching ? boardText.slice(0, revealed) : boardText;

  return (
    <main className="workspace">
      <aside className="chat-panel" aria-label="MindLoom chat">
        <header className="chat-header">
          <div className="brand-mark" aria-hidden="true">M</div>
          <div><strong>MindLoom</strong><span>Personal learning space</span></div>
          <span className="online-dot" title="Ready" />
        </header>

        <div className="chat-intro">
          <span className="eyebrow">YOUR AI TEACHER</span>
          <h1>আজ কী শিখবে?</h1>
          <p>প্রশ্ন করো। বোর্ডে লেখা ও কণ্ঠে ব্যাখ্যা—একসাথে অনুসরণ করো।</p>
        </div>

        <section className="conversation" aria-label="Conversation" aria-live="polite">
          {messages.map((message, index) => (
            <article className={`message ${message.role}`} key={`${index}-${message.role}`}>
              {message.role === "assistant" && <span className="message-avatar">M</span>}
              <p>{message.text}</p>
            </article>
          ))}
          {busy && <div className="thinking"><span /><span /><span /> প্রশ্নটি বুঝে নিচ্ছি…</div>}
          <div ref={chatEndRef} />
        </section>

        <form className="composer" onSubmit={submit}>
          <label htmlFor="question-input">আপনার প্রশ্ন</label>
          <textarea
            id="question-input"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            maxLength={6000}
            rows={3}
            placeholder="যেমন: সালোকসংশ্লেষণ কীভাবে ঘটে?"
            disabled={busy}
          />
          {error && <p className="error-text" role="alert">{error}</p>}
          <div className="composer-footer">
            <span>{question.length}/6000</span>
            <button className="send-button" type="submit" disabled={busy || !question.trim()}>
              {busy ? "অপেক্ষা করুন…" : "পাঠান"} <span aria-hidden="true">↗</span>
            </button>
          </div>
        </form>
        <p className="privacy-note">উত্তর AI দিয়ে তৈরি হয়। গুরুত্বপূর্ণ তথ্য যাচাই করে নিন।</p>
      </aside>

      <section className="board-panel" aria-label="Interactive teaching board">
        <header className="board-toolbar">
          <div className="board-heading">
            <span className="board-kicker">LIVE LESSON BOARD</span>
            <strong>{result?.lesson?.title || "আপনার শেখার বোর্ড"}</strong>
          </div>
          <div className="board-actions">
            {result && <span className="lesson-meta">{result.route?.subject || "general"} · {stepIndex + 1}/{steps.length}</span>}
            {result && !teaching && (
              <button className="play-button" type="button" onClick={() => { setStepIndex(0); setRevealed(0); setTeaching(true); }}>
                <span aria-hidden="true">▶</span> শুরু করুন
              </button>
            )}
            {teaching && <button className="stop-button" type="button" onClick={stopTeaching}>থামান</button>}
          </div>
        </header>

        <div className="board-stage">
          <div className="board-paper">
            {!result ? (
              <div className="board-empty">
                <div className="empty-pen" aria-hidden="true">✎</div>
                <span className="eyebrow">READY WHEN YOU ARE</span>
                <h2>এখানেই পাঠ তৈরি হবে</h2>
                <p>বাম পাশের চ্যাটে একটি প্রশ্ন পাঠান। আপনার শিক্ষক ধাপে ধাপে বোর্ডে লিখবেন এবং একই সময়ে ব্যাখ্যা করবেন।</p>
                <div className="empty-lines" aria-hidden="true"><i /><i /><i /></div>
              </div>
            ) : current ? (
              <div className="writing-area" aria-live="polite">
                <div className="writing-label"><span>বোর্ড নোট</span><span>{progress}% সম্পন্ন</span></div>
                <h2>{result.lesson?.title}</h2>
                <p className="spoken-text">{current.say}</p>
                <div className="chalk-content">
                  <span>{visibleBoard}</span>
                  {teaching && <span className="pen-cursor" aria-label="লেখা হচ্ছে">✎</span>}
                </div>
                {current.draw?.type === "graph" && current.draw.expression && (
                  <p className="graph-caption">y = {current.draw.expression}</p>
                )}
              </div>
            ) : null}
          </div>
        </div>

        <footer className="board-footer">
          <div className="progress-wrap"><span style={{ width: `${progress}%` }} /></div>
          <div className="board-controls">
            <button type="button" className="nav-button" onClick={() => changeStep(stepIndex - 1)} disabled={!result || stepIndex === 0 || teaching}>← আগের ধাপ</button>
            <span className="step-counter">{result ? `ধাপ ${stepIndex + 1} / ${steps.length}` : "পাঠের অপেক্ষায়"}</span>
            <button type="button" className="nav-button" onClick={() => changeStep(stepIndex + 1)} disabled={!result || stepIndex >= steps.length - 1 || teaching}>পরের ধাপ →</button>
          </div>
          {voiceError && <p className="voice-warning" role="status">{voiceError}</p>}
          <p className="compat-note">ভয়েসের জন্য আপনার ব্রাউজার ও ডিভাইসের speech support প্রয়োজন।</p>
        </footer>
      </section>
    </main>
  );
}
