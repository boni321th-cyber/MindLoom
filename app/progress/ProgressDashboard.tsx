"use client";

import { useCallback, useEffect, useState } from "react";

type Position = {
  available: boolean; reason?: string; grade_level?: string; cohort_size?: number;
  rank?: number; percentile?: number; own_score?: number; attempts_total?: number; skills_tracked?: number;
};
type Weakness = {
  subject: string; skill_key: string; mastery_score: number; attempts_total: number;
  status: string; severity: string; recent_accuracy: number | null; accuracy_change: number | null;
  median_response_time_ms: number | null; confidence: string;
  top_error: { code: string; label: string; occurrences: number } | null; next_action: string;
};
type Data = {
  profile: { grade_level?: string | null; display_name?: string | null } | null;
  position: Position;
};
type Roadmap = {
  summary: { sessions_total: number; sessions_completed: number; skills_tracked: number; attempts_total?: number };
  weakness_analysis: Weakness[];
  recommendations: { subject: string; skill_key: string; recommendation_type: string; reason_code: string }[];
};

const subjects: Record<string,string> = { mathematics:"গণিত", physics:"পদার্থবিজ্ঞান", chemistry:"রসায়ন" };

export default function ProgressDashboard() {
  const [position, setPosition] = useState<Data | null>(null);
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [grade, setGrade] = useState("");
  const [busy, setBusy] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setBusy(true); setError("");
    try {
      const [p, r] = await Promise.all([
        fetch("/api/progress/position", { cache:"no-store" }),
        fetch("/api/progress/roadmap", { cache:"no-store" }),
      ]);
      const pd = await p.json(), rd = await r.json();
      if (!p.ok || !r.ok) throw new Error(pd.detail || rd.detail || "অগ্রগতি লোড করা যায়নি।");
      setPosition(pd); setRoadmap(rd.roadmap);
      setGrade(pd.profile?.grade_level || "");
    } catch (e) {
      setError(e instanceof Error ? e.message : "সংযোগ সমস্যা হয়েছে।");
    } finally { setBusy(false); }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function saveGrade(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!grade) return;
    setSaving(true); setError("");
    try {
      const response = await fetch("/api/progress/profile", {
        method:"POST", headers:{"Content-Type":"application/json"},
        body:JSON.stringify({grade_level:grade}),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "শ্রেণি সংরক্ষণ করা যায়নি।");
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "সংরক্ষণ করা যায়নি।"); }
    finally { setSaving(false); }
  }

  if (busy && !position) return <main className="progress-shell"><p>তোমার শেখার তথ্য লোড হচ্ছে…</p></main>;

  const p = position?.position;
  const weak = roadmap?.weakness_analysis || [];
  const sessions = roadmap?.summary;

  return (
    <main className="progress-shell">
      <header className="progress-header">
        <a href="/" className="progress-brand">MindLoom</a>
        <nav><a href="/">শেখার ঘরে ফিরো</a></nav>
      </header>
      <section className="progress-intro">
        <p className="progress-eyebrow">STUDENT LEARNING PROFILE</p>
        <h1>তোমার শেখার অবস্থান</h1>
        <p>এখানে তোমার অনুশীলন, দক্ষতার প্রমাণ, উন্নতি এবং যেসব বিষয়ে আরও কাজ দরকার—সব একসাথে দেখা যাবে।</p>
      </section>

      {error && <p className="progress-error" role="alert">{error}</p>}

      <section className="progress-grid">
        <article className="progress-card position-card">
          <div className="progress-card-top"><span>সমমানের শিক্ষার্থীদের মধ্যে অবস্থান</span><span className="progress-symbol">↗</span></div>
          {p?.available ? (
            <>
              <div className="position-number">#{p.rank}<small> / {p.cohort_size}</small></div>
              <p className="position-caption">একই শ্রেণির তুলনাযোগ্য শিক্ষার্থীদের মধ্যে তোমার অবস্থান</p>
              <div className="position-track"><span style={{width:`${Math.max(2,Math.min(100,p.percentile || 0))}%`}} /></div>
              <div className="position-foot"><strong>শীর্ষ {Math.ceil(((p.rank ?? 1) / (p.cohort_size ?? 1)) * 100)}%</strong><span>{p.percentile}% পারসেন্টাইল</span></div>
              <p className="position-note">তুলনা করা হয়েছে {p.cohort_size} জন একই শ্রেণির শিক্ষার্থীর সঙ্গে; প্রত্যেকের অন্তত ১০টি উত্তর ও ৩টি দক্ষতার রেকর্ড আছে।</p>
            </>
          ) : (
            <div className="position-empty">
              <strong>{p?.reason === "more_evidence_needed" ? "আরও অনুশীলন দরকার" : p?.reason === "cohort_too_small" ? "তুলনার তথ্য এখনো কম" : "শ্রেণি নির্বাচন করো"}</strong>
              <p>{p?.reason === "more_evidence_needed" ? "অবস্থান দেখানোর আগে অন্তত ১০টি উত্তর ও ৩টি দক্ষতার পর্যাপ্ত প্রমাণ দরকার।" : p?.reason === "cohort_too_small" ? "একই শ্রেণিতে অন্তত ১০ জনের পর্যাপ্ত অনুশীলনের তথ্য হলে তুলনামূলক অবস্থান দেখানো হবে।" : "তোমার শ্রেণি দিলে একই শ্রেণির পর্যাপ্ত তথ্য থাকলে তুলনামূলক অবস্থান হিসাব করা যাবে।"}</p>
            </div>
          )}
          <form className="grade-form" onSubmit={saveGrade}>
            <label htmlFor="grade-level">তোমার শ্রেণি</label>
            <select id="grade-level" value={grade} onChange={e=>setGrade(e.target.value)} required>
              <option value="">শ্রেণি নির্বাচন</option>
              {["6","7","8","9","10","11","12"].map(x=><option key={x} value={x}>শ্রেণি {x}</option>)}
              <option value="other">অন্যান্য</option>
            </select>
            <button disabled={!grade || saving}>{saving ? "সংরক্ষণ হচ্ছে…" : "সংরক্ষণ"}</button>
          </form>
        </article>

        <article className="progress-card stats-card">
          <div className="progress-card-top"><span>তোমার শেখার সারাংশ</span><span className="progress-symbol">◎</span></div>
          <div className="stat-grid">
            <div><strong>{sessions?.sessions_total ?? 0}</strong><span>শুরু করা পাঠ</span></div>
            <div><strong>{sessions?.sessions_completed ?? 0}</strong><span>সম্পন্ন পাঠ</span></div>
            <div><strong>{sessions?.skills_tracked ?? 0}</strong><span>চর্চা করা দক্ষতা</span></div>
            <div><strong>{sessions?.attempts_total ?? 0}</strong><span>মূল্যায়িত উত্তর</span></div>
          </div>
          <p className="position-note">অবস্থান ও দুর্বলতার বিশ্লেষণ কেবল সংরক্ষিত অনুশীলনের তথ্যের ওপর ভিত্তি করে। পর্যাপ্ত তথ্য না থাকলে অনুমান করে র‍্যাঙ্ক দেখানো হয় না।</p>
        </article>
      </section>

      <section className="weakness-section">
        <div className="weakness-heading">
          <div><p className="progress-eyebrow">PERSONALIZED DIAGNOSTICS</p><h2>দুর্বলতা ও দক্ষতার বিশ্লেষণ</h2></div>
          <span>{weak.length}টি দক্ষতা বিশ্লেষণ</span>
        </div>
        {weak.length ? (
          <div className="weakness-list">
            {weak.map((item,index)=>(
              <article className="weakness-card" key={item.subject+item.skill_key}>
                <div className="weakness-main">
                  <div className="weakness-title"><span className={`severity-dot ${item.severity}`} /><div><strong>{item.skill_key.replaceAll("-"," ")}</strong><small>{subjects[item.subject] || item.subject}</small></div></div>
                  <div className="weakness-score"><strong>{item.mastery_score.toFixed(0)}%</strong><small>{item.status}</small></div>
                </div>
                <div className="mastery-track"><span style={{width:`${Math.max(0,Math.min(100,item.mastery_score))}%`}} /></div>
                <div className="weakness-metrics">
                  <span>মোট উত্তর: {item.attempts_total}</span>
                  <span>সাম্প্রতিক সঠিকতা: {item.recent_accuracy === null ? "—" : `${item.recent_accuracy}%`}</span>
                  <span>উন্নতি: {item.accuracy_change === null ? "তথ্য নেই" : `${item.accuracy_change > 0 ? "+" : ""}${item.accuracy_change}%`}</span>
                  <span>মাঝারি উত্তর-সময়: {item.median_response_time_ms === null ? "তথ্য নেই" : `${(item.median_response_time_ms / 1000).toFixed(1)} সেকেন্ড`}</span>
                  <span>বিশ্লেষণের নির্ভরযোগ্যতা: {item.confidence}</span>
                </div>
                {item.top_error && <p className="weakness-error">বারবার দেখা ভুল: {item.top_error.label} ({item.top_error.occurrences} বার)</p>}
                <p className="weakness-action"><strong>পরবর্তী করণীয়:</strong> {item.next_action}</p>
              </article>
            ))}
          </div>
        ) : (
          <div className="empty-diagnostics"><strong>এখনো বিশ্লেষণের মতো পর্যাপ্ত মূল্যায়ন নেই</strong><p>পাঠ শেষ করলেই দক্ষতার স্কোর তৈরি হয় না। প্রতিটি বিষয়ের অনুশীলনী ও মূল্যায়িত উত্তর সংরক্ষিত হলে এখানে ধারণাগত ভুল, সূত্র, হিসাব, একক ও যুক্তির সমস্যা আলাদা করে দেখা যাবে।</p></div>
        )}
      </section>

      <section className="progress-disclaimer">
        <strong>একটি গুরুত্বপূর্ণ বিষয়</strong>
        <p>এই বিশ্লেষণ তোমাকে স্থায়ীভাবে “দুর্বল” বলে চিহ্নিত করে না। নতুন অনুশীলনে ফল বদলালে দক্ষতার অবস্থাও বদলাবে। র‍্যাঙ্ক কেবল পর্যাপ্ত, একই শ্রেণির তুলনাযোগ্য তথ্য থাকলেই দেখানো হয়।</p>
      </section>
    </main>
  );
}
