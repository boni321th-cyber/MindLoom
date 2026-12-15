import { Suspense } from "react";
import LoginForm from "./LoginForm";

export default function LoginPage() {
  return <main className="auth-shell"><Suspense fallback={<section className="auth-card">MindLoom</section>}><LoginForm /></Suspense></main>;
}
