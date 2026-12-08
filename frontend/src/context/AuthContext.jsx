import React, { createContext, useCallback, useEffect, useState } from "react";
import {
  clearStoredAuthSession,
  fetchCurrentUser,
  loginUser,
  logoutUser,
  readStoredAuthSession,
  registerUser,
  updateStoredAuthUser,
  writeStoredAuthSession,
} from "../services/api";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => readStoredAuthSession()?.user ?? null);
  const [loading, setLoading] = useState(false);

  const refreshUser = useCallback(async () => {
    try {
      const me = await fetchCurrentUser();
      setUser(me);
      updateStoredAuthUser(me);
      return me;
    } catch (err) {
      if (err?.status === 401 || err?.status === 403) {
        clearStoredAuthSession();
        setUser(null);
      }
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    // Verify session & wake backend in the background without blocking initial route render.
    refreshUser();
  }, [refreshUser]);

  useEffect(() => {
    const handleUnauthorized = () => {
      clearStoredAuthSession();
      setUser(null);
    };
    window.addEventListener("careerfit:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("careerfit:unauthorized", handleUnauthorized);
  }, []);

  const login = useCallback(async (credentials) => {
    const data = await loginUser(credentials);
    if (data?.user) {
      writeStoredAuthSession({
        user: data.user,
        accessToken: data.access_token || null,
        expiresInSeconds: data.expires_in_seconds || 3600,
      });
    }
    setUser(data.user || null);
    setLoading(false);
    return data;
  }, []);

  const register = useCallback(async (payload) => {
    return registerUser(payload);
  }, []);

  const logout = useCallback(async () => {
    try {
      await logoutUser();
    } catch {
      // Clear local session even if the backend request fails or session already expired.
    } finally {
      clearStoredAuthSession();
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        loading,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
