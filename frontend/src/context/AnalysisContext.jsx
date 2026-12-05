import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  deleteAnalysisById,
  deleteJobDescriptionById,
  deleteResumeById,
  fetchAnalysisById,
  fetchAnalysisHistory,
  fetchJobDescriptions,
  fetchResumes,
} from "../services/api";
import { useAuth } from "../hooks/useAuth";

const AnalysisContext = createContext(null);

export function AnalysisProvider({ children }) {
  const { user, loading: authLoading } = useAuth();
  const [latestAnalysis, setLatestAnalysis] = useState(null);
  const [latestLoading, setLatestLoading] = useState(false);
  const [latestError, setLatestError] = useState("");
  const [history, setHistory] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [jobDescriptions, setJobDescriptions] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(false);

  const refreshHistory = useCallback(async () => {
    if (!user) {
      setHistory([]);
      setResumes([]);
      setJobDescriptions([]);
      setLatestAnalysis(null);
      return;
    }

    setHistoryLoading(true);
    try {
      const [analysesData, resumesData, jdsData] = await Promise.all([
        fetchAnalysisHistory(),
        fetchResumes(),
        fetchJobDescriptions(),
      ]);
      const nextHistory = Array.isArray(analysesData) ? analysesData : [];
      setHistory(nextHistory);
      setResumes(Array.isArray(resumesData) ? resumesData : []);
      setJobDescriptions(Array.isArray(jdsData) ? jdsData : []);
    } catch {
      // Errors are surfaced on explicit actions; keep workspace stable on background load.
    } finally {
      setHistoryLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (authLoading) return;
    if (user) {
      refreshHistory();
    } else {
      setHistory([]);
      setResumes([]);
      setJobDescriptions([]);
      setLatestAnalysis(null);
      setLatestError("");
    }
  }, [authLoading, user, refreshHistory]);

  const loadLatestAnalysis = useCallback(async () => {
    if (!user) {
      setLatestAnalysis(null);
      return null;
    }
    setLatestLoading(true);
    setLatestError("");
    try {
      const list = await fetchAnalysisHistory();
      const items = Array.isArray(list) ? list : [];
      setHistory(items);
      if (items.length === 0) {
        setLatestAnalysis(null);
        return null;
      }
      const detailed = await fetchAnalysisById(items[0].id);
      setLatestAnalysis(detailed);
      return detailed;
    } catch (err) {
      setLatestError(err.message || "Failed to load latest analysis.");
      return null;
    } finally {
      setLatestLoading(false);
    }
  }, [user]);

  const removeAnalysis = useCallback(
    async (analysisId) => {
      await deleteAnalysisById(analysisId);
      setHistory((prev) => prev.filter((item) => item.id !== analysisId));
      setLatestAnalysis((prev) => (prev?.id === analysisId ? null : prev));
    },
    []
  );

  const removeResume = useCallback(async (resumeId) => {
    await deleteResumeById(resumeId);
    setResumes((prev) => prev.filter((item) => item.id !== resumeId));
  }, []);

  const removeJobDescription = useCallback(async (jdId) => {
    await deleteJobDescriptionById(jdId);
    setJobDescriptions((prev) => prev.filter((item) => item.id !== jdId));
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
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
    throw new Error("useAnalysis must be used within an AnalysisProvider");
  }
  return ctx;
}
