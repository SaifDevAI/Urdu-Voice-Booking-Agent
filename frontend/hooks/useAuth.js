"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch } from "../lib/api";

const TOKEN_KEY = "uvba_token";
const USER_KEY = "uvba_user";
const AUTH_EVENT = "uvba-auth-change";

export function useAuth({ redirectIfUnauth = false } = {}) {
  const router = useRouter();
  const [token, setToken] = useState(null);
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const syncFromStorage = useCallback(() => {
    try {
      const savedToken = localStorage.getItem(TOKEN_KEY);
      const savedUser = localStorage.getItem(USER_KEY);
      if (savedToken) {
        setToken(savedToken);
        setUser(savedUser ? JSON.parse(savedUser) : null);
      } else {
        setToken(null);
        setUser(null);
        if (redirectIfUnauth) {
          router.replace("/login");
        }
      }
    } catch {
      setToken(null);
      setUser(null);
      if (redirectIfUnauth) {
        router.replace("/login");
      }
    } finally {
      setLoading(false);
    }
  }, [redirectIfUnauth, router]);

  useEffect(() => {
    syncFromStorage();
    window.addEventListener(AUTH_EVENT, syncFromStorage);
    window.addEventListener("storage", syncFromStorage);
    return () => {
      window.removeEventListener(AUTH_EVENT, syncFromStorage);
      window.removeEventListener("storage", syncFromStorage);
    };
  }, [syncFromStorage]);

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    setToken(null);
    setUser(null);
    window.dispatchEvent(new Event(AUTH_EVENT));
    router.push("/login");
  }, [router]);

  const login = useCallback(async (email, password) => {
    const formBody = new URLSearchParams();
    formBody.append("username", email.trim());
    formBody.append("password", password);

    const data = await apiFetch("/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formBody.toString(),
    });

    localStorage.setItem(TOKEN_KEY, data.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(data.user));
    setToken(data.access_token);
    setUser(data.user);
    window.dispatchEvent(new Event(AUTH_EVENT));
    return data;
  }, []);

  const register = useCallback(async (name, email, password) => {
    return apiFetch("/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
  }, []);

  const authFetch = useCallback(
    async (path, options = {}) => {
      const activeToken = token || localStorage.getItem(TOKEN_KEY);
      if (!activeToken) {
        logout();
        throw new Error("Not authenticated");
      }

      try {
        return await apiFetch(path, {
          ...options,
          headers: {
            ...(options.headers || {}),
            Authorization: `Bearer ${activeToken}`,
          },
        });
      } catch (err) {
        if (err.status === 401) {
          logout();
        }
        throw err;
      }
    },
    [token, logout]
  );

  return { token, user, loading, login, register, logout, authFetch };
}
