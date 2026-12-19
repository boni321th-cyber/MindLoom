"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import type { Session } from "@supabase/supabase-js";
import { getSupabase } from "../lib/supabase";

type LessonStep = { say: string; draw?: { content?: string; expression?: string } };
type Lesson = {
  ok: boolean;
  error?: string;
  detail?: string | { message?: string; code?: string };
  lesson?: { title?: string; steps: LessonStep[] };
  route?: { subject?: string; level?: string; language?: string };
  session?: { id: string; status: string };
  saved?: boolean;
  usage?: { plan?: string; lessons?: { used?: number; limit?: number; used_today?: number; limit_today?: number } };
};
type Progress = {
  stats: { sessions: number; completed: number; completion_rate: number; skills_tracked: number };
  sessions: { id: string; subject: string; topic_title: string; status: string }[];
  mastery: { subject: string; skill_key: string; mastery_score: number }[];
  weaknesses: { subject: string; skill_key: string; error_code: string; occurrences: number }[];
  recommendations: { subject: string; skill_key: string; recommendation_type: string; reason_code: string }[];
};
type QuizQuestion = { id: string; question: string; options: string[] };
type QuizFeedback = { is_correct: boolean; explanation: string; mastery?: { mastery_score: number } };
type FreeTierUsage = {
  plan: { name: string; lessons: { daily_limit: number; monthly_limit: number }; assessments: { daily_limit: number; monthly_limit: number } };
  usage: {
    lessons: { used_today: number; daily_limit: number; remaining_today: number; used_this_month: number; monthly_limit: number; remaining_this_month: number };
    assessments: { used_today: number; daily_limit: number; remaining_today: number; used_this_month: number; monthly_limit: number; remaining_this_month: number };
  };
};

const API_BASE_URL = (process.env.NEXT_PUBLIC_API_BASE_URL || "").replace(/\/+$/, "");
function apiUrl(path: string) {
  return `${API_BASE_URL}${path}`;
}

export default function Home() {
  const sb = getSupabase();
  const [session, setSession] = useState<Session | null>(null);
  const [ready, setReady] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [authMsg, setAuthMsg] = useState("");
  const [progress, setProgress] = useState<Progress | null>(null);
  const [freeTier, setFreeTier] = useState<FreeTierUsage | null>(null);
  const [question, setQuestion] = useState("");
  const [selectedSubject, setSelectedSubject] = useState("general");
  const [lesson, setLesson] = useState<Lesson | null>(null);
  const [step, setStep] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(2.2);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [quiz, setQuiz] = useState<QuizQuestion[]>([]);
  const [quizIndex, setQuizIndex] = useState(0);
  const [selected, setSelected] = useState("");
  const [feedback, setFeedback] = useState<QuizFeedback | null>(null);
  const [quizScore, setQuizScore] = useState(0);
  const [quizError, setQuizError] = useState("");
  const [quizBusy, setQuizBusy] = useState(false);
  const [chatOpen, setChatOpen] = useState(true);

  const steps = lesson?.lesson?.steps ?? [];
  const current = steps[step];
  const total = steps.length;
  const progressPercent = total ? Math.round(((step + 1) / total) * 100) : 0;
  const supabaseReady = Boolean(sb);

  async function load(token: string) {
    const response = await fetch(apiUrl("/api/progress"), {
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    });
    const data = await response.json();
    if (response.status === 401) {
      // The API independently verifies the JWT with Supabase Auth. If that
      // verification fails, clear the stale local session instead of leaving
      // the workspace looking signed in while every protected request fails.
      if (sb) await sb.auth.signOut({ scope: "local" });
      throw new Error(data.detail || "সেশন শেষ হয়েছে। আবার sign in করো।");
    }
    if (!response.ok) throw new Error(data.detail || "অগ্রগতি লোড করা যায়নি");
    setProgress(data);
    try {
      const usageResponse = await fetch(apiUrl("/api/usage"), {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
      });
      if (usageResponse.ok) setFreeTier(await usageResponse.json());
    } catch {
      // Usage display is non-critical; progress must remain available if this endpoint is down.
    }
  }

  useEffect(() => {
    if (!sb) { setReady(true); return; }
    const supabase = sb;
    let active = true;
    async function initializeSession() {
      try {
        const { data, error: sessionError } = await supabase.auth.getSession();
        if (sessionError) throw sessionError;
        if (!active) return;
        setSession(data.session);
        if (data.session) {
          try {
            await load(data.session.access_token);
          } catch (e) {
            if (active) setError(e instanceof Error ? e.message : "অগ্রগতি লোড করা যায়নি");
          }
        }
      } catch (e) {
        if (active) setAuthMsg(e instanceof Error ? e.message : "সেশন যাচাই করা যায়নি। আবার sign in করো।");
      } finally {
        if (active) setReady(true);
      }
    }
    void initializeSession();
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, next) => {
      if (!active) return;
      setSession(next);
      if (next) {
        void load(next.access_token).catch((e) => {
          if (active) setError(e instanceof Error ? e.message : "অগ্রগতি লোড করা যায়নি");
        });
      } else {
        setProgress(null);
        setFreeTier(null);
        setError("");
      }
    });
    return () => { active = false; subscription.unsubscribe(); };
  }, [sb]);

  useEffect(() => {
    if (!playing || !current?.say) return;

    // Advance only after the current narration finishes. A fixed timer used to
    // cancel long utterances and desynchronize speech from the visible board.
    let cancelled = false;
    const finishStep = () => {
      if (cancelled) return;
      if (step >= total - 1) {
        setPlaying(false);
      } else {
        setStep(step + 1);
      }
    };

    if (!("speechSynthesis" in window)) {
      const words = current.say.trim().split(/\s+/).filter(Boolean).length;
      const duration = Math.min(15000, Math.max(1800, words * 420 * (speed / 2.2)));
      const timer = globalThis.setTimeout(finishStep, duration);
      return () => {
        cancelled = true;
        globalThis.clearTimeout(timer);
      };
    }

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(current.say);
    utterance.lang = /[\u0980-\u09FF]/.test(current.say) ? "bn-BD" : "en-US";
    utterance.rate = Math.max(0.65, Math.min(1.15, 0.88 * Math.sqrt(2.2 / speed)));
    utterance.onend = finishStep;
    utterance.onerror = (event) => {
      if (cancelled || event.error === "canceled" || event.error === "interrupted") return;
      setError("ভয়েস চালানো যায়নি। আবার চেষ্টা করো।");
      setPlaying(false);
    };
    window.speechSynthesis.speak(utterance);
    return () => {
      cancelled = true;
      utterance.onend = null;
      utterance.onerror = null;
      window.speechSynthesis.cancel();
    };
  }, [step, playing, current?.say, total, speed]);

  async function auth(event: FormEvent) {
    event.preventDefault();
    if (!sb) return;
    setBusy(true); setAuthMsg("");
    try {
      let userId: string | undefined;
      if (mode === "signup") {
        const { data, error: authError } = await sb.auth.signUp({ email, password });
        if (authError) throw authError;
        userId = data.user?.id;
        if (!data.session) { setAuthMsg("ইমেইল verification সম্পন্ন করে তারপর sign in করো।"); return; }
      } else {
        const { data, error: authError } = await sb.auth.signInWithPassword({ email, password });
        if (authError) throw authError;
        userId = data.user.id;
      }
      if (userId) {
        const { data: profile, error: profileError } = await sb.from("student_profiles")
          .select("user_id").eq("user_id", userId).maybeSingle();
        if (profileError) throw profileError;
        if (!profile) {
          const { error: insertError } = await sb.from("student_profiles").insert({
            user_id: userId, display_name: email.split("@")[0], preferred_language: "bn",
          });
          if (insertError) throw insertError;
        }
      }
    } catch (e) {
      setAuthMsg(e instanceof Error ? e.message : "অ্যাকাউন্ট যাচাই করা যায়নি।");
    } finally { setBusy(false); }
  }

  async function ask(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) return;
    // Guest lessons are public and are not attached to a student profile.
    setChatOpen(false);
    setBusy(true); setError(""); setLesson(null); setStep(0); setPlaying(false);
    setQuiz([]); setFeedback(null);
    try {
      const token = session?.access_token;
      const response = await fetch(apiUrl("/api/lesson"), {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
        body: JSON.stringify({ question: question.trim(), subject: selectedSubject }),
      });
      const data: Lesson = await response.json();
      if (!response.ok || !data.ok || !data.lesson?.steps?.length) {
        const detail = typeof data.detail === "string" ? data.detail : data.detail?.message;
        throw new Error(detail || data.error || "পাঠ তৈরি করা যায়নি");
      }
      setLesson(data); setPlaying(true);
      if (token) await load(token);
    } catch (e) {
      setError(e instanceof Error ? e.message : "সংযোগ সমস্যা");
    } finally { setBusy(false); }
  }

  async function complete() {
    if (!lesson?.session || !session) return;
    const response = await fetch(apiUrl(`/api/sessions/${lesson.session.id}/complete`), {
      method: "PATCH", headers: { Authorization: `Bearer ${session.access_token}` },
    });
    const data = await response.json();
    if (!response.ok) { setError(data.detail || "আপডেট ব্যর্থ"); return; }
    await load(session.access_token);
    setLesson({ ...lesson, session: { ...lesson.session, status: "completed" } });
  }

  async function generateQuiz() {
    if (!lesson?.session || !session) return;
    setQuizBusy(true); setQuizError(""); setFeedback(null); setQuiz([]);
    try {
      const response = await fetch(apiUrl("/api/assessment/generate"), {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.access_token}` },
        body: JSON.stringify({ session_id: lesson.session.id }),
      });
      const data = await response.json();
      if (!response.ok) {
        const detail = typeof data.detail === "string" ? data.detail : data.detail?.message;
        throw new Error(detail || "অনুশীলনী তৈরি হয়নি");
      }
      setQuiz(data.questions); setQuizIndex(0); setSelected(""); setQuizScore(0);
    } catch (e) { setQuizError(e instanceof Error ? e.message : "অনুশীলনী তৈরি হয়নি"); }
    finally { setQuizBusy(false); }
  }

  async function submitQuizAnswer() {
    const item = quiz[quizIndex];
    if (!item || !selected || !session) return;
    setQuizBusy(true); setQuizError("");
    try {
      const response = await fetch(apiUrl("/api/assessment/submit"), {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${session.access_token}` },
        body: JSON.stringify({ question_id: item.id, selected_option: selected }),
      });
      const data: QuizFeedback = await response.json();
      if (!response.ok) throw new Error((data as unknown as { detail?: string }).detail || "উত্তর জমা হয়নি");
      setFeedback(data);
      if (data.is_correct) setQuizScore((value) => value + 1);
      await load(session.access_token);
    } catch (e) { setQuizError(e instanceof Error ? e.message : "উত্তর জমা হয়নি"); }
    finally { setQuizBusy(false); }
  }

  function togglePlayback() {
    if (playing) { setPlaying(false); window.speechSynthesis?.cancel(); }
    else { if (step >= total - 1) setStep(0); setPlaying(true); }
  }

  const boardLines = useMemo(() => steps.slice(0, step + 1), [steps, step]);

  return (
    <main className={`workspace${chatOpen ? "" : " chat-closed"}`}>
      {chatOpen && <aside className="chat-sidebar">
        <header className="workspace-brand">
          <button type="button" className="chat-toggle sidebar-toggle" onClick={() => setChatOpen(false)} aria-label="সাইডবার বন্ধ করুন" title="সাইডবার বন্ধ করুন">☰</button>
          <strong>MindLoom</strong>
        </header>

        <div className="sidebar-scroll">
          {!ready ? null : !session ? (
            <section className="account-card">
              <p className="subtle">Guest mode: sign in ছাড়াই পাঠ তৈরি করা যাবে। Guest হিসেবে প্রতি ঘণ্টায় সর্বোচ্চ ২টি পাঠ; guest progress account-এ সংরক্ষণ হয় না। Free account খুললে প্রতিদিন ৫টি এবং মাসে ৫০টি পাঠ, সঙ্গে অগ্রগতি সংরক্ষণ পাবে।</p>
              {supabaseReady ? (
                <form onSubmit={auth}>
                  <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="ইমেইল" aria-label="ইমেইল" />
                  <input type="password" minLength={8} required value={password} onChange={(e) => setPassword(e.target.value)} placeholder="পাসওয়ার্ড" aria-label="পাসওয়ার্ড" />
                  <div className="account-actions">
                    <button className="small-primary" disabled={busy}>{mode === "login" ? "Sign in" : "অ্যাকাউন্ট তৈরি"}</button>
                    <button type="button" className="text-button" onClick={() => setMode(mode === "login" ? "signup" : "login")}>{mode === "login" ? "নতুন অ্যাকাউন্ট" : "Sign in"}</button>
                  </div>
                  {authMsg && <p className="subtle" role="status">{authMsg}</p>}
                </form>
              ) : (
                <div className="auth-config-notice" role="status">
                  <strong>অ্যাকাউন্ট ব্যবস্থা এখনো সংযুক্ত হয়নি</strong>
                  <p>এই ওয়েবসাইটে Supabase publishable key configure করা নেই। তাই নিরাপদ sign-up/sign-in চালু করা যাচ্ছে না।</p>
                  <p className="subtle">সংযোগ সম্পন্ন হলে এখানে ইমেইল দিয়ে নতুন account তৈরি ও sign in করা যাবে।</p>
                </div>
              )}
            </section>
          ) : (
            <section className="account-card">
              <div className="section-heading"><strong>তোমার শেখার অগ্রগতি</strong><button className="text-button" onClick={() => sb?.auth.signOut()}>Sign out</button></div>
              <p className="subtle account-email">{session.user.email}</p>
              {freeTier && <div className="free-tier-usage" aria-label="Free plan usage">
                <h3>{freeTier.plan.name} plan · $0</h3>
                <p className="subtle">পাঠ: আজ {freeTier.usage.lessons.used_today}/{freeTier.usage.lessons.daily_limit} · মাসে {freeTier.usage.lessons.used_this_month}/{freeTier.usage.lessons.monthly_limit}</p>
                <p className="subtle">অনুশীলনী: আজ {freeTier.usage.assessments.used_today}/{freeTier.usage.assessments.daily_limit} · মাসে {freeTier.usage.assessments.used_this_month}/{freeTier.usage.assessments.monthly_limit}</p>
                <p className="subtle">সব ২৫টি subject · Browser voice ও visuals অন্তর্ভুক্ত</p>
              </div>}
              {progress && <>
                <div className="mini-stats">
                  <div><strong>{progress.stats.sessions}</strong><span>পাঠ</span></div>
                  <div><strong>{progress.stats.completed}</strong><span>সম্পন্ন</span></div>
                  <div><strong>{progress.stats.skills_tracked}</strong><span>দক্ষতা</span></div>
                </div>
                <h3>দক্ষতার অগ্রগতি</h3>
                {progress.mastery.slice(0, 5).map((item, index) => (
                  <div className="mastery-item" key={item.subject + item.skill_key + index}>
                    <div><span>{item.skill_key}</span><b>{Math.round(Number(item.mastery_score))}%</b></div>
                    <div className="mastery-track"><i style={{ width: `${Math.max(0, Math.min(100, Number(item.mastery_score) || 0))}%` }} /></div>
                  </div>
                ))}
                <h3>যেসব বিষয়ে অনুশীলন দরকার</h3>
                {progress.weaknesses.slice(0, 4).map((item, index) => <p className="subtle list-line" key={index}>{item.subject} · {item.skill_key} ({item.occurrences})</p>)}
                <h3>পরবর্তী পরামর্শ</h3>
                {progress.recommendations.slice(0, 4).map((item, index) => <p className="subtle list-line" key={index}>{item.skill_key} · {item.recommendation_type}</p>)}
              </>}
              {session.user.app_metadata?.role === "admin" && <a className="admin-link" href="/admin">Admin panel</a>}
            </section>
          )}
        </div>

        <footer className="chat-footer">
          <form className="composer" onSubmit={ask}>
            <textarea id="question" maxLength={6000} value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="এখানে বার্তা লিখুন…"
              aria-label="বার্তা লিখুন"
            />
            <button className="send-button" aria-label="পাঠান" title="পাঠান" disabled={busy || !question.trim()}>
              {busy ? "…" : "↑"}
            </button>
            {error && <p className="inline-error" role="alert">{error}</p>}
          </form>
          <div className="subject-picker">
            <select id="subject-select" value={selectedSubject}
              onChange={(event) => setSelectedSubject(event.target.value)}
              aria-label="বিষয় নির্বাচন">
              <option value="general">সাধারণ</option>
              <option value="mathematics">গণিত</option>
              <option value="physics">পদার্থবিজ্ঞান</option>
              <option value="chemistry">রসায়ন</option>
              <option value="biology">জীববিজ্ঞান</option>
              <option value="english">ইংরেজি</option>
              <option value="bangla">বাংলা</option>
              <option value="geography">ভূগোল</option>
              <option value="ict">তথ্য ও যোগাযোগ প্রযুক্তি</option>
              <option value="electronics">ইলেকট্রনিক্স</option>
              <option value="astronomy">জ্যোতির্বিজ্ঞান</option>
              <option value="statistics">পরিসংখ্যান</option>
              <option value="economics">অর্থনীতি</option>
              <option value="history">ইতিহাস</option>
              <option value="science">সাধারণ বিজ্ঞান</option>
              <option value="music">সঙ্গীত</option>
              <option value="computer_science">কম্পিউটার বিজ্ঞান</option>
              <option value="business_management">ব্যবসা ও ব্যবস্থাপনা</option>
              <option value="accounting_finance">হিসাববিজ্ঞান ও অর্থনীতি</option>
              <option value="psychology">মনোবিজ্ঞান</option>
              <option value="sociology_anthropology">সমাজবিজ্ঞান ও নৃবিজ্ঞান</option>
              <option value="political_science">রাষ্ট্রবিজ্ঞান</option>
              <option value="philosophy_ethics">দর্শন ও নৈতিকতা</option>
              <option value="law">আইন</option>
              <option value="engineering">প্রকৌশল</option>
              <option value="health_sports_science">স্বাস্থ্য ও ক্রীড়া বিজ্ঞান</option>
              <option value="arts_design">শিল্প ও নকশা</option>
            </select>
          </div>
        </footer>
      </aside>}

      <section className="teaching-stage" aria-label="Teaching board">
        <header className={`board-toolbar${lesson?.lesson ? "" : " board-toolbar-empty"}`}>
          {!chatOpen && <button type="button" className="chat-toggle" onClick={() => setChatOpen(true)} aria-label="সাইডবার খুলুন" title="সাইডবার খুলুন">☰</button>}
          {lesson?.lesson && <><div><span className="live-dot" /> TEACHING BOARD <span className="toolbar-divider">/</span> {lesson?.route?.subject || "LESSON"}</div>
          <div className="board-toolbar-right">
            {lesson?.saved && <span className="saved-label">পাঠ সংরক্ষিত</span>}
            {lesson && <span className="step-counter">{Math.min(step + 1, total)} / {total} ধাপ</span>}
          </div></>}
        </header>

        {lesson?.lesson && (
          <div className="board-content">
            <div className="lesson-heading">
              <p className="eyebrow">{lesson.route?.subject || "LESSON"} · {lesson.route?.level || "BEGINNER"}</p>
              <h2>{lesson.lesson.title || "তোমার পাঠ"}</h2>
              <div className="lesson-progress"><i style={{ width: `${progressPercent}%` }} /></div>
            </div>
            <div className="chalkboard" aria-live="polite">
              {boardLines.map((item, index) => (
                <article className={index === step ? "board-line active-line" : "board-line"} key={index}>
                  <span className="line-number">{String(index + 1).padStart(2, "0")}</span>
                  <div className="line-body">
                    <p>{item.say}</p>
                    {(item.draw?.content || item.draw?.expression) && <pre>{item.draw.content || item.draw.expression}</pre>}
                  </div>
                </article>
              ))}
              {playing && <span className="writing-cursor" aria-label="লেখা চলছে" />}
            </div>
            <div className="board-controls">
              <div className="playback-controls">
                <button className="control-button play-control" onClick={togglePlayback}>{playing ? "বিরতি" : step >= total - 1 ? "আবার চালাও" : "চালু করো"}</button>
                <button className="control-button" disabled={step === 0} onClick={() => { setPlaying(false); setStep((v) => Math.max(0, v - 1)); }}>আগের ধাপ</button>
                <button className="control-button" disabled={step >= total - 1} onClick={() => { setPlaying(false); setStep((v) => Math.min(total - 1, v + 1)); }}>পরের ধাপ</button>
                <label className="speed-control">লেখার গতি
                  <select value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
                    <option value={3.2}>ধীর</option><option value={2.2}>স্বাভাবিক</option><option value={1.4}>দ্রুত</option>
                  </select>
                </label>
              </div>
              <div className="lesson-actions">
                {lesson.session?.status !== "completed" && lesson.session && <button className="control-button finish-control" onClick={() => void complete()}>পাঠ সম্পন্ন</button>}
                {lesson.session && session && <button className="control-button" disabled={quizBusy} onClick={() => void generateQuiz()}>{quizBusy ? "তৈরি হচ্ছে…" : "অনুশীলনী"}</button>}
              </div>
            </div>
            {quiz.length > 0 && <section className="quiz-panel">
              <div className="section-heading"><strong>পাঠভিত্তিক অনুশীলন</strong><span>{quizIndex < quiz.length ? `প্রশ্ন ${quizIndex + 1}/${quiz.length}` : "সম্পন্ন"} · সঠিক {quizScore}</span></div>
              {quizIndex < quiz.length ? <>
                <h3>{quiz[quizIndex].question}</h3>
                <div className="quiz-options">{quiz[quizIndex].options.map((option, index) => {
                  const letter = String.fromCharCode(65 + index);
                  return <label className="quiz-option" key={index}><input type="radio" name="quiz-answer" value={letter} checked={selected === letter} disabled={!!feedback} onChange={() => setSelected(letter)} /><span>{letter}. {option}</span></label>;
                })}</div>
                {feedback && <div className="quiz-feedback"><strong>{feedback.is_correct ? "সঠিক উত্তর!" : "আবার চেষ্টা করো।"}</strong><p>{feedback.explanation}</p></div>}
                {!feedback ? <button className="small-primary" disabled={!selected || quizBusy} onClick={() => void submitQuizAnswer()}>উত্তর জমা দাও</button> : <button className="small-primary" onClick={() => { setQuizIndex((v) => v + 1); setSelected(""); setFeedback(null); }}>পরের প্রশ্ন</button>}
              </> : <p>অনুশীলন শেষ: {quiz.length}টির মধ্যে {quizScore}টি সঠিক।</p>}
              {quizError && <p className="inline-error">{quizError}</p>}
            </section>}
          </div>
        )}
      </section>
    </main>
  );
}
