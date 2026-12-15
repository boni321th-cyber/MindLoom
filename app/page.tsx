"use client";

import { FormEvent, useEffect, useId, useRef, useState } from "react";
import AccountButton from "./components/AccountButton";

type Draw = { type?: string; content?: string; expression?: string; diagram?: { nodes: { id: string; label: string }[]; edges: { from: string; to: string; label?: string }[] } };
type Step = { say: string; draw: Draw };
type LessonResult = {
  ok: boolean;
  error?: string;
  detail?: string;
  lesson?: { title?: string; steps: Step[] };
  route?: { subject?: string; level?: string; language?: string };
};
type ChatMessage = { id: number; role: "user" | "assistant"; text: string };

const STARTER = "আমি MindLoom। বাম পাশে প্রশ্ন করো—ডান পাশের বোর্ডে ধাপে ধাপে লেখা ও ব্যাখ্যা দেখাবে।";

function DiagramView({ spec }: { spec: NonNullable<Draw["diagram"]> }) {
  const markerId = useId().replace(/:/g, "");
  const nodes = spec.nodes.slice(0, 8);
  const height = Math.max(150, nodes.length * 76 + 24);
  const positions = new Map(nodes.map((node, index) => [node.id, { x: 300, y: 38 + index * 76 }] as [string, { x: number; y: number }]));
  return (
    <svg className="shared-diagram" viewBox={`0 0 600 ${height}`} role="img" aria-label="শিক্ষণ ডায়াগ্রাম">
      <defs><marker id={markerId} markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#64748b" /></marker></defs>
      {spec.edges.slice(0, 12).map((edge, index) => {
        const from = positions.get(edge.from), to = positions.get(edge.to);
        if (!from || !to) return null;
        return <g key={index}><path d={`M ${from.x} ${from.y + 20} L ${to.x} ${to.y - 20}`} className="diagram-edge" markerEnd={"url(#" + markerId + ")"} />
          {edge.label && <text x="316" y={(from.y + to.y) / 2} className="diagram-edge-label">{edge.label}</text>}</g>;
      })}
      {nodes.map((node) => {
        const point = positions.get(node.id)!;
        return <g key={node.id}><rect x="155" y={point.y - 22} width="290" height="44" rx="10" className="diagram-node" />
          <text x="300" y={point.y + 5} textAnchor="middle" className="diagram-node-label">{node.label}</text></g>;
      })}
    </svg>
  );
}

export default function Home() {
  const [question, setQuestion] = useState("");
  const [selectedSubject, setSelectedSubject] = useState("auto");
  const [result, setResult] = useState<LessonResult | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([{ id: 0, role: "assistant", text: STARTER }]);
  const [stepIndex, setStepIndex] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [playing, setPlaying] = useState(false);
  const [written, setWritten] = useState(0);
  const [boardHistory, setBoardHistory] = useState<Step[]>([]);
  const [voiceAvailable, setVoiceAvailable] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);
  const writeTimerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const playbackTokenRef = useRef(0);
  const audioUrlRef = useRef<string | null>(null);
  const writingDoneRef = useRef(false);
  const speechDoneRef = useRef(false);
  const autoAdvanceRef = useRef(false);
  const progressSessionIdRef = useRef<string | null>(null);

  const steps = result?.lesson?.steps ?? [];
  const current = steps[stepIndex];
  const boardText = current?.draw?.content || current?.draw?.expression || "";
  const visibleBoardText = boardText.slice(0, written);

  useEffect(() => {
    setVoiceAvailable(typeof window !== "undefined" && typeof Audio !== "undefined");
    return () => {
      if (writeTimerRef.current) clearInterval(writeTimerRef.current);
      audioRef.current?.pause();
      if (audioUrlRef.current) URL.revokeObjectURL(audioUrlRef.current);
    };
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, busy]);

  function stopLesson() {
    playbackTokenRef.current += 1;
    if (writeTimerRef.current) clearInterval(writeTimerRef.current);
    writeTimerRef.current = null;
    audioRef.current?.pause();
    audioRef.current = null;
    if (audioUrlRef.current) { URL.revokeObjectURL(audioUrlRef.current); audioUrlRef.current = null; }
    autoAdvanceRef.current = false;
    writingDoneRef.current = false;
    speechDoneRef.current = false;
    setPlaying(false);
  }

  async function playStep(index = stepIndex, lessonSteps: Step[] = steps, continueAutomatically = true) {
    const item = lessonSteps[index];
    if (!item) return;
    stopLesson();
    const playbackToken = playbackTokenRef.current;
    autoAdvanceRef.current = continueAutomatically;
    writingDoneRef.current = false;
    speechDoneRef.current = false;
    setStepIndex(index);
    const textToWrite = item.draw?.content || item.draw?.expression || "";
    setWritten(0);
    setPlaying(true);

    const playNarration = async (text: string, language: "bengali" | "english", revealBoard: boolean) => {
      if (!text.trim()) return;
      const response = await fetch("/api/voice", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, language }),
      });
      if (!response.ok) {
        const detail = await response.text();
        throw new Error(detail || "ভয়েস তৈরি করা যায়নি।");
      }
      const blob = await response.blob();
      if (playbackToken !== playbackTokenRef.current) return;
      const url = URL.createObjectURL(blob);
      audioUrlRef.current = url;
      const audio = new Audio(url);
      audioRef.current = audio;
      if (revealBoard) {
        audio.ontimeupdate = () => {
          const duration = Number.isFinite(audio.duration) && audio.duration > 0 ? audio.duration : 0;
          if (duration) setWritten(Math.min(textToWrite.length, Math.floor((audio.currentTime / duration) * textToWrite.length)));
        };
      }
      await new Promise<void>((resolve, reject) => {
        audio.onended = () => resolve();
        audio.onpause = () => resolve();
        audio.onerror = () => reject(new Error("অডিও চালানো যায়নি।"));
        audio.play().catch(reject);
      });
      if (playbackToken !== playbackTokenRef.current) return;
      if (revealBoard) setWritten(textToWrite.length);
      audioRef.current = null;
      URL.revokeObjectURL(url);
      audioUrlRef.current = null;
    };

    try {
      const language = /[\u0980-\u09FF]/.test(item.say + textToWrite) ? "bengali" : "english";
      // First the teacher speaks the exact board content while the reveal is driven
      // by the MP3 playback clock; then the teacher explains that completed writing.
      await playNarration(textToWrite, language, true);
      if (playbackToken !== playbackTokenRef.current) return;
      await playNarration(item.say, language, false);
      if (playbackToken !== playbackTokenRef.current) return;
      setBoardHistory((history) => [...history, item]);
      writingDoneRef.current = true;
      speechDoneRef.current = true;
      if (!autoAdvanceRef.current) {
        setPlaying(false);
        return;
      }
      if (index + 1 < lessonSteps.length) {
        await playStep(index + 1, lessonSteps, true);
      } else {
        autoAdvanceRef.current = false;
        const sessionId = progressSessionIdRef.current;
        if (sessionId) {
          void fetch(`/api/progress/sessions/${sessionId}/complete`, { method: "POST" })
            .then((response) => { if (!response.ok) setError("পাঠ শেষ হয়েছে, তবে অগ্রগতি সম্পন্ন হিসেবে সংরক্ষণ করা যায়নি।"); })
            .catch(() => setError("পাঠ শেষ হয়েছে, তবে অগ্রগতি সংরক্ষণে সংযোগ সমস্যা হয়েছে।"));
        }
        setPlaying(false);
      }
    } catch (error) {
      autoAdvanceRef.current = false;
      setPlaying(false);
      setError(error instanceof Error ? error.message : "ভয়েস চালু করা যায়নি।");
    }
  }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const clean = question.trim();
    if (!clean || busy) return;
    stopLesson();
    setBusy(true);
    setError("");
    setResult(null);
    setBoardHistory([]);
    setStepIndex(0);
    setWritten(0);
    setMessages((items) => [...items, { id: Date.now(), role: "user", text: clean }]);
    setQuestion("");
    try {
      const response = await fetch("/api/lesson", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: clean, subject: selectedSubject === "auto" ? null : selectedSubject }),
      });
      const data = (await response.json()) as LessonResult;
      if (!response.ok || !data.ok || !data.lesson?.steps?.length) {
        throw new Error(data.detail || data.error || "পাঠ তৈরি করা যায়নি।");
      }
      setResult(data);
      progressSessionIdRef.current = null;
      const routedSubject = data.route?.subject;
      if (routedSubject && ["mathematics", "physics", "chemistry"].includes(routedSubject)) {
        try {
          const progressResponse = await fetch("/api/progress/sessions", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              subject: routedSubject,
              topic_key: `lesson-${Date.now()}`,
              topic_title: data.lesson?.title || clean.slice(0, 160),
              level: data.route?.level || "beginner",
            }),
          });
          if (progressResponse.ok) {
            const progressData = await progressResponse.json();
            progressSessionIdRef.current = progressData.session?.id || null;
          } else {
            setError("পাঠ তৈরি হয়েছে, কিন্তু শেখার অগ্রগতি সংরক্ষণ শুরু করা যায়নি।");
          }
        } catch {
          setError("পাঠ তৈরি হয়েছে, কিন্তু অগ্রগতি সার্ভিসে সংযোগ করা যায়নি।");
        }
      }
      // Start the first board-writing + narration step automatically after the lesson is rendered.
      void playStep(0, data.lesson!.steps, true);
      setMessages((items) => [...items, {
        id: Date.now() + 1,
        role: "assistant",
        text: `${data.lesson?.title || "পাঠ তৈরি হয়েছে"} — ${data.lesson?.steps?.length || 0}টি ধাপে বোর্ডে লেখা ও ব্যাখ্যা স্বয়ংক্রিয়ভাবে শুরু হচ্ছে।`,
      }]);
    } catch (err) {
      const message = err instanceof Error ? err.message : "সংযোগ করা যায়নি।";
      setError(message);
      setMessages((items) => [...items, { id: Date.now() + 2, role: "assistant", text: message }]);
    } finally {
      setBusy(false);
    }
  }

  function changeStep(next: number) {
    stopLesson();
    setStepIndex(next);
    setBoardHistory(steps.slice(0, next));
    const text = steps[next]?.draw?.content || steps[next]?.draw?.expression || "";
    setWritten(text.length);
  }

  return (
    <main className="workspace">
      <aside className="chat-panel" aria-label="MindLoom chat">
        <header className="chat-header">
          <div className="chat-brand"><strong>MindLoom</strong><span>তোমার AI শিক্ষক</span></div>
          <span className="status-dot" title="Ready" /><a className="account-button" href="/practice">অনুশীলন</a><a className="account-button" href="/progress">আমার অগ্রগতি</a><AccountButton />
        </header>
        <div className="chat-intro">
          <p className="eyebrow">LEARNING SPACE</p>
          <h1>কী শিখতে চাও?</h1>
          <p>প্রশ্ন করো। বোর্ডে ধীরে ধীরে বুঝে নাও।</p>
        </div>
        <div className="chat-history" aria-live="polite">
          {messages.map((message) => (
            <div className={`message ${message.role}`} key={message.id}>
              <p>{message.text}</p>
            </div>
          ))}
          {busy && <div className="typing-state"><span /><span /><span /> প্রশ্নটি বুঝছি…</div>}
          <div ref={chatEndRef} />
        </div>
        <form className="chat-composer" onSubmit={submit}>
          <label className="subject-picker-label" htmlFor="subject">বিষয় নির্বাচন</label>
          <select id="subject" className="subject-picker" value={selectedSubject} onChange={(event) => setSelectedSubject(event.target.value)}>
            <option value="auto">স্বয়ংক্রিয়ভাবে বুঝে নাও</option>
            <option value="mathematics">গণিত</option><option value="physics">পদার্থবিজ্ঞান</option>
            <option value="chemistry">রসায়ন</option><option value="biology">জীববিজ্ঞান</option>
            <option value="geography">ভূগোল</option><option value="ict">তথ্য ও যোগাযোগ প্রযুক্তি</option>
            <option value="statistics">পরিসংখ্যান</option><option value="economics">অর্থনীতি</option>
            <option value="bangla">বাংলা</option><option value="english">English</option>
            <option value="electronics">Electronics</option><option value="astronomy">Astronomy</option>
            <option value="music">Music</option>
          </select>
          <label className="sr-only" htmlFor="question">তোমার প্রশ্ন</label>
          <textarea id="question" rows={3} maxLength={6000} value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="এখানে প্রশ্ন লিখো…" />
          <div className="composer-footer">
            <span>{question.length}/6000</span>
            <button className="send-button" type="submit" disabled={busy || !question.trim()} aria-label="প্রশ্ন পাঠাও">
              {busy ? "…" : "পাঠাও"} <span aria-hidden="true">↗</span>
            </button>
          </div>
          {error && <p className="inline-error" role="alert">{error}</p>}
        </form>
        <p className="privacy-note">উত্তর যাচাই করে শেখার অভ্যাস গড়ে তোলো।</p>
      </aside>

      <section className="board-workspace" aria-label="Interactive teaching board">
        <header className="board-topbar">
          <div className="board-heading">
            <span className="board-kicker">LESSON BOARD</span>
            <strong>{result?.lesson?.title || "তোমার শেখার বোর্ড"}</strong>
          </div>
          <div className="board-meta">
            {result?.route?.subject && <span>{result.route.subject}</span>}
            {result?.route?.level && <span>{result.route.level}</span>}
            <span className="live-indicator"><i /> {playing ? "চলছে" : "প্রস্তুত"}</span>
          </div>
        </header>

        <div className="board-paper-wrap">
          <div className="paper-toolbar"><span><i className="pen-icon" /> DIGITAL WHITEBOARD</span><span>{steps.length ? `ধাপ ${stepIndex + 1} / ${steps.length}` : "READY TO LEARN"}</span></div>
          <article className="whiteboard" aria-live="polite">
            {!current ? (
              <div className="board-empty">
                <div className="empty-illustration" aria-hidden="true"><span /><span /><span /><i /></div>
                <h2>এখানে তোমার পাঠ তৈরি হবে</h2>
                <p>বাম পাশের চ্যাটে প্রশ্ন লিখলে এই বোর্ডে শিক্ষক ধাপে ধাপে লিখবেন।</p>
              </div>
            ) : (
              <div className="writing-area">
                <h2>{result?.lesson?.title}</h2>
                <div className="board-lesson-history">
                  {boardHistory.map((entry, index) => (
                    <section className="board-written-step" key={index}>
                      <div className="board-step-number">{index + 1}</div>
                      <div className="board-step-body">
                        <div className="board-content">{entry.draw?.content || entry.draw?.expression || ""}</div>
                        {entry.draw?.type === "diagram" && entry.draw.diagram && <DiagramView spec={entry.draw.diagram} />}
                        <p className="teacher-caption">{entry.say}</p>
                      </div>
                    </section>
                  ))}
                  {playing && (
                    <section className="board-written-step active-writing">
                      <div className="board-step-number">{boardHistory.length + 1}</div>
                      <div className="board-step-body">
                        <div className="board-content">
                          {visibleBoardText}
                          {written < boardText.length && <span className="writing-caret" aria-label="লেখা হচ্ছে" />}
                        </div>
                        {current.draw?.type === "diagram" && current.draw.diagram && <DiagramView spec={current.draw.diagram} />}
                        {current.draw?.type === "graph" && <p className="board-caption">গ্রাফের রূপ: {current.draw.expression}</p>}
                        <p className="teacher-caption">{current.say}</p>
                      </div>
                    </section>
                  )}
                  {!playing && boardHistory.length < stepIndex + 1 && (
                    <section className="board-written-step">
                      <div className="board-step-number">{stepIndex + 1}</div>
                      <div className="board-step-body">
                        <div className="board-content">{visibleBoardText}</div>
                        {current.draw?.type === "diagram" && current.draw.diagram && <DiagramView spec={current.draw.diagram} />}
                        <p className="teacher-caption">{current.say}</p>
                      </div>
                    </section>
                  )}
                </div>
              </div>
            )}
          </article>
          <div className="paper-footer"><span>MindLoom · Interactive learning canvas</span><span>প্রতিটি ধাপ মনোযোগ দিয়ে পড়ো</span></div>
        </div>

        <footer className="board-controls">
          <div className="step-controls">
            <button type="button" className="control-button" onClick={() => changeStep(Math.max(0, stepIndex - 1))} disabled={!steps.length || stepIndex === 0}>← <span>আগের ধাপ</span></button>
            <span className="step-count">{steps.length ? `${stepIndex + 1} / ${steps.length}` : "— / —"}</span>
            <button type="button" className="control-button" onClick={() => changeStep(Math.min(steps.length - 1, stepIndex + 1))} disabled={!steps.length || stepIndex >= steps.length - 1}><span>পরের ধাপ</span> →</button>
          </div>
          <div className="play-controls">
            <button type="button" className="play-button" onClick={() => playing ? stopLesson() : playStep(stepIndex, steps, true)} disabled={!current}>
              <span aria-hidden="true">{playing ? "Ⅱ" : "▶"}</span>{playing ? "থামাও" : "আবার চালু করুন"}
            </button>
            <button type="button" className="restart-button" onClick={() => { stopLesson(); setBoardHistory([]); setWritten(0); void playStep(0, steps, true); }} disabled={!current}>আবার শুরু</button>
          </div>
          {!voiceAvailable && <p className="compat-note">এই ব্রাউজারে অডিও চালানো যাবে না।</p>}
        </footer>
      </section>
    </main>
  );
}
