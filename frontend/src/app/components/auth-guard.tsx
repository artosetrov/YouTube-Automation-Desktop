"use client";

import { createContext, useContext, useCallback, useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase/client";

type AuthContextValue = { isAuthenticated: boolean };

const AuthContext = createContext<AuthContextValue>({ isAuthenticated: false });

export const useAuth = () => useContext(AuthContext);

export function AuthGuard({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  const isAuthPage = pathname?.startsWith("/auth");

  const refreshToken = useCallback(async () => {
    const {
      data: { session },
    } = await supabase.auth.getSession();
    setIsAuthenticated(!!session);
    return session;
  }, []);

  useEffect(() => {
    let mounted = true;

    const init = async () => {
      const session = await refreshToken();
      if (!mounted) return;
      if (!session && !isAuthPage) {
        router.replace("/auth");
        return;
      }
      setLoading(false);
    };

    init();

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async () => {
      if (!mounted) return;
      await refreshToken();
      const {
        data: { session },
      } = await supabase.auth.getSession();
      if (!session && !isAuthPage) router.replace("/auth");
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [isAuthPage, refreshToken, router]);

  if (loading && !isAuthPage) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <p className="text-muted-foreground">Загрузка…</p>
      </div>
    );
  }

  return (
    <AuthContext.Provider value={{ isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  );
}
