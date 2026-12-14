"use client";

import { FormEvent, useState } from "react";
import { useSearchParams } from "next/navigation";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const search = useSearchParams();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const supabase = createClient();
      if (mode === "signup") {
        const { data, error } = await supabase.auth.signUp({
          email: email.trim(),
          password,
          options: {
            data: { full_name: fullName.trim() },
            emailRedirectTo: `${window.location.origin}/auth/callback`,
          },
        });
        if (error) throw error;
        if (!data.session) {
          setMessage("অ্যাকাউন্ট তৈরি হয়েছে। ইমেইলে আসা confirmation link খুলে লগইন সম্পন্ন করো।");
        } else {
          window.location.assign("/");
        }
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
        if (error) throw error;
        const requested = search.get("next") || "/";
        window.location.assign(requested.startsWith("/") && !requested.startsWith("//") ? requested : "/");
      }
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "লগইন সম্পন্ন করা যায়নি।");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card">
        <a className="auth-brand" href="/">MindLoom</a>
        <p className="auth-eyebrow">YOUR LEARNING SPACE</p>
        <h1>{mode === "signin" ? "আবার শেখা শুরু করো" : "নতুন শিক্ষার্থী অ্যাকাউন্ট"}</h1>
        <p className="auth-description">নিজের শেখার অগ্রগতি সংরক্ষণ করতে প্রবেশ করো।</p>
        {search.get("setup") === "supabase" && <p className="auth-notice">Supabase চালু করতে Vercel environment variables সেট করতে হবে।</p>}
        {search.get("error") === "confirmation" && <p className="auth-notice">ইমেইল confirmation সম্পন্ন হয়নি। লিংকটি আবার পরীক্ষা করো।</p>}
        <form onSubmit={submit} className="auth-form">
          {mode === "signup" && (
            <label>নাম<input autoComplete="name" value={fullName} onChange={e => setFullName(e.target.value)} maxLength={100} required /></label>
          )}
          <label>ইমেইল<input type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} maxLength={254} required /></label>
          <label>পাসওয়ার্ড<input type="password" autoComplete={mode === "signin" ? "current-password" : "new-password"} value={password} onChange={e => setPassword(e.target.value)} minLength={8} maxLength={128} required /></label>
          <button type="submit" disabled={busy}>{busy ? "অপেক্ষা করো…" : mode === "signin" ? "লগইন" : "অ্যাকাউন্ট তৈরি"}</button>
        </form>
        {message && <p className="auth-message" role="status">{message}</p>}
        <p className="auth-switch">
          {mode === "signin" ? "নতুন এখানে? " : "আগে থেকেই অ্যাকাউন্ট আছে? "}
          <button type="button" onClick={() => { setMode(mode === "signin" ? "signup" : "signin"); setMessage(""); }}>
            {mode === "signin" ? "সাইন আপ" : "লগইন"}
          </button>
        </p>
      </section>
    </main>
  );
}
