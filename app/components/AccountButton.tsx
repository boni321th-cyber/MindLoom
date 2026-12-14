"use client";

import { useState } from "react";
import { createClient } from "../../lib/supabase/client";

export default function AccountButton() {
  const [busy, setBusy] = useState(false);
  async function signOut() {
    setBusy(true);
    try {
      const supabase = createClient();
      await supabase.auth.signOut();
      window.location.assign("/login");
    } finally {
      setBusy(false);
    }
  }
  return <button type="button" className="account-button" onClick={signOut} disabled={busy}>{busy ? "…" : "লগআউট"}</button>;
}
