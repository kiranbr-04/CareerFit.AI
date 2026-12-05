import React, { useEffect } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, ArrowRight, FileSearch, History, Loader2, RefreshCw } from "lucide-react";
import AnalysisDashboard from "../components/AnalysisDashboard";
import { useAnalysis } from "../context/AnalysisContext";
import { useAuth } from "../hooks/useAuth";

export default function AnalysisResultsPage() {
  const { latestAnalysis, latestLoading, latestError, loadLatestAnalysis } = useAnalysis();
  const { user } = useAuth();

  useEffect(() => {
    if (!latestAnalysis) {
      loadLatestAnalysis();
    }
  }, [latestAnalysis, loadLatestAnalysis, user?.id]);

  if (latestLoading && !latestAnalysis) {
    return (
      <div className="card" style={{ textAlign: "center", padding: "48px 24px" }}>
        <Loader2 size={32} color="#2563eb" className="mx-auto animate-spin" style={{ marginBottom: "12px" }} />
        <h1 style={{ margin: "0 0 8px", fontSize: "20px" }}>Loading Latest Report</h1>
        <p style={{ margin: 0, color: "#475569", fontSize: "14px" }}>
          Retrieving your most recent completed analysis...
        </p>
      </div>
    );
  }

  if (latestError && !latestAnalysis) {
    return (
      <div className="card" style={{ textAlign: "center", padding: "48px 24px" }}>
        <AlertCircle size={34} color="#dc2626" style={{ marginBottom: "12px" }} />
        <h1 style={{ margin: "0 0 8px", fontSize: "21px" }}>Unable to Load Latest Report</h1>
        <p style={{ margin: "0 0 20px", color: "#475569" }}>{latestError}</p>
        <div style={{ display: "flex", justifyContent: "center", gap: "12px", flexWrap: "wrap" }}>
          <button type="button" className="btn btn-primary" onClick={() => loadLatestAnalysis(true)}>
            <RefreshCw size={15} />
            <span>Retry</span>
          </button>
          <Link to="/analyze" className="btn btn-secondary">
            Start New Analysis
          </Link>
        </div>
      </div>
    );
  }

  if (!latestAnalysis) {
    return (
      <div className="card" style={{ textAlign: "center", padding: "48px 24px" }}>
        <FileSearch size={36} color="#2563eb" style={{ marginBottom: "12px" }} />
        <h1 style={{ margin: "0 0 8px", fontSize: "22px" }}>No Completed Analysis Report Yet</h1>
        <p style={{ margin: "0 0 20px", color: "#475569", maxWidth: "560px", marginInline: "auto" }}>
          No saved analysis was found for your active account. Upload a resume and
          paste a job description to generate your first matching report.
        </p>
        <div style={{ display: "flex", justifyContent: "center", gap: "12px", flexWrap: "wrap" }}>
          <Link to="/analyze" className="btn btn-primary">
            <span>Start Resume Analysis</span>
            <ArrowRight size={16} />
          </Link>
          <Link to="/history" className="btn btn-secondary">
            <History size={16} />
            <span>View Analysis History</span>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <div className="page-header" style={{ marginBottom: "4px" }}>
        <div>
          <h1 className="page-title">Latest Analysis Report</h1>
          <p className="page-subtitle">
            Most recent saved compatibility breakdown between your resume and job description.
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => loadLatestAnalysis(true)}
            disabled={latestLoading}
          >
            <RefreshCw size={15} />
            <span>{latestLoading ? "Refreshing..." : "Refresh"}</span>
          </button>
          <Link to="/analyze" className="btn btn-primary">
            <span>Run New Analysis</span>
            <ArrowRight size={15} />
          </Link>
        </div>
      </div>
      <AnalysisDashboard analysis={latestAnalysis} />
    </div>
  );
}
