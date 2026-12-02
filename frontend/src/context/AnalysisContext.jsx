import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  deleteAnalysisById,
  deleteJobDescriptionById,
  deleteResumeById,
  fetchAnalysisById,
  fetchAnalysisHistory,
  fetchCurrentUser,
  fetchJobDescriptions,
  fetchResumes,
  getStoredToken,
  loginUser,
  logoutUser,
  registerUser,
} from "../services/api";

const AnalysisContext = createContext(null);

export function AnalysisProvider({ children }) {
  const [user, setUser] = useState(null);
  const [latestAnalysis, setLatestAnalysis] = useState(null);
  const [latestLoading, setLatestLoading] = useState(false);
  const [latestError, setLatestError] = useState("");
  const [history, setHistory] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [jobDescriptions, setJobDescriptions] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const loadUserProfile = useCallback(async () => {
    try {
      const profile = await fetchCurrentUser();
      setUser(profile);
    } catch {
      setUser(null);
    }
  }, []);

  const refreshHistory = useCallback(async () => {
    setHistoryLoading(true);
    try {
      const [analysesData, resumesData, jdsData] = await Promise.all([
        fetchAnalysisHistory(),
        fetchResumes(),
        fetchJobDescriptions(),
      ]);
      setHistory(analysesData || []);
      setResumes(resumesData || []);
      setJobDescriptions(jdsData || []);
      return analysesData || [];
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    if (getStoredToken()) {
      loadUserProfile();
    }
    refreshHistory().catch(() => {});
  }, [loadUserProfile, refreshHistory]);

  const loadLatestAnalysis = useCallback(async (forceRefresh = false) => {
    if (latestAnalysis && !forceRefresh) {
      return latestAnalysis;
    }
    setLatestLoading(true);
    setLatestError("");
    try {
      const list = await fetchAnalysisHistory(1, 0);
      if (!list || list.length === 0) {
        setLatestAnalysis(null);
        return null;
      }
      const detail = await fetchAnalysisById(list[0].id);
      setLatestAnalysis(detail);
      return detail;
    } catch (err) {
      setLatestError(err.message || "Unable to load the latest analysis report from the server.");
      return null;
    } finally {
      setLatestLoading(false);
    }
  }, [latestAnalysis]);

  const signIn = useCallback(
    async ({ email, password }) => {
      const data = await loginUser({ email, password });
      setUser(data.user);
      setLatestAnalysis(null);
      await refreshHistory();
      return data.user;
    },
    [refreshHistory]
  );

  const register = useCallback(
    async ({ name, email, password }) => {
      const data = await registerUser({ name, email, password });
      setUser(data.user);
      setLatestAnalysis(null);
      await refreshHistory();
      return data.user;
    },
    [refreshHistory]
  );

  const signOut = useCallback(async () => {
    logoutUser();
    setUser(null);
    setLatestAnalysis(null);
    await refreshHistory();
  }, [refreshHistory]);

  const removeAnalysis = useCallback(
    async (id) => {
      await deleteAnalysisById(id);
      setHistory((prev) => prev.filter((item) => item.id !== id));
      if (latestAnalysis?.id === id) {
        setLatestAnalysis(null);
      }
    },
    [latestAnalysis]
  );

  const removeResume = useCallback(async (resumeId) => {
    await deleteResumeById(resumeId);
    setResumes((prev) => prev.filter((r) => r.id !== resumeId));
    setHistory((prev) => prev.filter((item) => item.resume_id !== resumeId));
    setLatestAnalysis((prev) => (prev?.resume?.id === resumeId ? null : prev));
  }, []);

  const removeJobDescription = useCallback(async (jdId) => {
    await deleteJobDescriptionById(jdId);
    setJobDescriptions((prev) => prev.filter((j) => j.id !== jdId));
    setHistory((prev) => prev.filter((item) => item.job_description_id !== jdId));
    setLatestAnalysis((prev) => (prev?.job_description?.id === jdId ? null : prev));
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
        user,
        signIn,
        register,
        signOut,
        latestAnalysis,
        setLatestAnalysis,
        latestLoading,
        latestError,
        loadLatestAnalysis,
        history,
        resumes,
        jobDescriptions,
        historyLoading,
        refreshHistory,
        removeAnalysis,
        removeResume,
        removeJobDescription,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext);
  if (!ctx) {
    throw new Error("useAnalysis must be used within AnalysisProvider");
  }
  return ctx;
}
