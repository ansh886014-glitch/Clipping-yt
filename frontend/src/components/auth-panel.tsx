"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { createClient } from "@/lib/supabase/client";

export function AuthPanel() {
  const [email, setEmail] = useState("");
  const [status, setStatus] = useState("Supabase optional");
  const supabase = createClient();

  async function sendMagicLink() {
    if (!supabase) {
      setStatus("Add Supabase URL and publishable key in .env.local");
      return;
    }
    const { error } = await supabase.auth.signInWithOtp({
      email,
      options: { emailRedirectTo: window.location.origin }
    });
    setStatus(error ? error.message : "Magic link sent");
  }

  async function signOut() {
    if (!supabase) return;
    await supabase.auth.signOut();
    setStatus("Signed out");
  }

  return (
    <Card className="p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-xl font-bold">Creator Auth</h2>
        <Badge>{status}</Badge>
      </div>
      <div className="grid gap-3">
        <Input value={email} onChange={(event) => setEmail(event.target.value)} placeholder="creator@email.com" type="email" />
        <div className="grid grid-cols-2 gap-3">
          <Button type="button" onClick={sendMagicLink}>Magic Link</Button>
          <Button type="button" variant="secondary" onClick={signOut}>Sign Out</Button>
        </div>
      </div>
    </Card>
  );
}
