"use client";

import { useEffect } from "react";

export default function YouTubeDonePage() {
  useEffect(() => {
    if (typeof window === "undefined") return;
    if (window.opener) {
      window.opener.postMessage({ type: "youtube-oauth-done" }, window.location.origin);
    }
    window.close();
  }, []);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-4">
      <p className="text-muted-foreground">Подключение YouTube завершено. Закрываю окно…</p>
    </div>
  );
}
