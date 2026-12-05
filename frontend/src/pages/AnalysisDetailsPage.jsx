import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, Loader2, Trash2 } from "lucide-react";
import AnalysisDashboard from "../components/AnalysisDashboard";
import { deleteAnalysisById, fetchAnalysisById } from "../services/api";
import { useAnalysis } from "../context/AnalysisContext";

export default function AnalysisDetailsPage() {
  const { id } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const { setLatestAnalysis } = useAnalysis();

  const [analysis, setAnalysis] = useState(location.state?.analysis || null);
  const [loading, setLoading] = useState(!location.state?.analysis);
  const [error, setError] = useState("");

  useEffect(() => {
    if (location.state?.analysis && location.state.analysis.id === id) {
      setLatestAnalysis(location.state.analysis);
      return;
    }
    setLoading(true);
    setError("");
    fetchAnalysisById(id)
      .then((data) => {
        setAnalysis(data);
        setLatestAnalysis(data);
      })
      .catch((err) => {
        setError(err.message || "Unable to load analysis details.");
      })
      .finally(() => setLoading(false));
  }, [id, location.state, setLatestAnalysis]);

  const handleDelete = async () => {
    try {
      await deleteAnalysisById(id);
      setLatestAnalysis(null);
      navigate("/history");
    } catch (err) {
      setError(err.message || "Failed to delete analysis.");
    }
  };

  if (loading) {
    return (
      <div className="card" style={{ display: "flex", alignItems: "center", gap: "10px" }}>
        <Loader2 size={18} className="animate-spin text-blue-600" />
        <span>Loading analysis report...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
        <div className="alert alert-error">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
        <div>
          <Link to="/history" className="btn btn-secondary">
            <ArrowLeft size={16} />
            <span>Back to History</span>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
      <div className="page-header" style={{ marginBottom: "4px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap" }}>
          <Link to="/history" className="btn btn-secondary btn-sm">
            <ArrowLeft size={15} />
            <span>History</span>
          </Link>
          <h1 className="page-title" style={{ fontSize: "22px" }}>
            Analysis Details
          </h1>
        </div>
        <div style={{ display: "flex", gap: "10px" }}>
          <Link to="/analyze" className="btn btn-primary btn-sm">
            New Analysis
          </Link>
          <button type="button" className="btn btn-danger-ghost" onClick={handleDelete}>
            <Trash2 size={14} />
            <span>Delete Report</span>
          </button>
        </div>
      </div>

      <AnalysisDashboard analysis={analysis} />
    </div>
  );
}
