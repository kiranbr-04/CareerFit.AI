import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowRight,
  Briefcase,
  Columns3,
  Download,
  Eye,
  FileText,
  Loader2,
  Trash2,
} from "lucide-react";
import { compareAnalyses, getAnalysisPdfUrl } from "../services/api";
import { useAnalysis } from "../context/AnalysisContext";
import { useAuth } from "../hooks/useAuth";

export default function AnalysisHistoryPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const {
    history,
    resumes,
    jobDescriptions,
    historyLoading,
    refreshHistory,
    removeAnalysis,
    removeResume,
    removeJobDescription,
  } = useAnalysis();

  const [selectedIds, setSelectedIds] = useState([]);
  const [comparison, setComparison] = useState(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState("");
  const [inspectedResume, setInspectedResume] = useState(null);
  const [inspectedJd, setInspectedJd] = useState(null);

  useEffect(() => {
    refreshHistory().catch((err) => {
      setError(err.message || "Unable to load your saved history.");
    });
  }, [refreshHistory, user]);

  const toggleSelect = (id) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) {
        return prev.filter((item) => item !== id);
      }
      if (prev.length >= 5) {
        return prev;
      }
      return [...prev, id];
    });
  };

  const handleCompare = async () => {
    if (selectedIds.length < 2) return;
    setError("");
    setComparing(true);
    try {
      const data = await compareAnalyses(selectedIds);
      setComparison(data);
    } catch (err) {
      setError(err.message || "Failed to compare selected analyses.");
    } finally {
      setComparing(false);
    }
  };

  const handleDeleteAnalysis = async (id) => {
    setError("");
    try {
      await removeAnalysis(id);
      setSelectedIds((prev) => prev.filter((item) => item !== id));
      setComparison(null);
    } catch (err) {
      setError(err.message || "Failed to delete analysis.");
    }
  };

  const handleDeleteResume = async (resumeId) => {
    setError("");
    try {
      await removeResume(resumeId);
      if (inspectedResume?.id === resumeId) {
        setInspectedResume(null);
      }
      setComparison(null);
    } catch (err) {
      setError(err.message || "Failed to delete resume.");
    }
  };

  const handleDeleteJd = async (jdId) => {
    setError("");
    try {
      await removeJobDescription(jdId);
      if (inspectedJd?.id === jdId) {
        setInspectedJd(null);
      }
      setComparison(null);
    } catch (err) {
      setError(err.message || "Failed to delete job description.");
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "22px" }}>
      <div className="page-header">
        <div>
          <h1 className="page-title">Analysis History &amp; Saved Records</h1>
          <p className="page-subtitle">
            Review your saved matching reports, uploaded resumes, and job descriptions,
            or compare multiple analyses side-by-side.
          </p>
        </div>
        <div style={{ display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={selectedIds.length < 2 || comparing}
            onClick={handleCompare}
          >
            {comparing ? <Loader2 size={16} className="animate-spin" /> : <Columns3 size={16} />}
            <span>Compare Selected ({selectedIds.length})</span>
          </button>
          <Link to="/analyze" className="btn btn-primary">
            <span>New Analysis</span>
            <ArrowRight size={16} />
          </Link>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" role="alert">
          <AlertCircle size={18} style={{ flexShrink: 0, marginTop: "2px" }} />
          <span>{error}</span>
        </div>
      )}

      {comparison && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
            <h2 className="section-title" style={{ margin: 0 }}>
              <Columns3 size={18} color="#2563eb" />
              <span>Multi-JD &amp; Resume Version Comparison</span>
            </h2>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => setComparison(null)}
            >
              Close Comparison
            </button>
          </div>

          <div className="table-wrap" style={{ marginBottom: "16px" }}>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Job Title</th>
                  <th>Resume (Version)</th>
                  <th>Overall</th>
                  <th>Mandatory</th>
                  <th>Tech Skills</th>
                  <th>Keyword Match</th>
                  <th>Matched / Missing</th>
                </tr>
              </thead>
              <tbody>
                {comparison.score_summary.map((row) => (
                  <tr key={row.analysis_id}>
                    <td style={{ fontWeight: 600 }}>{row.job_title}</td>
                    <td>
                      {row.resume_file_name} ({row.resume_version_label || "v1"})
                    </td>
                    <td>
                      <span className="badge badge-blue">{row.overall_score.toFixed(1)}%</span>
                    </td>
                    <td>{(row.mandatory_coverage_pct || 0).toFixed(1)}%</td>
                    <td>{row.technical_skills_matching_percentage.toFixed(1)}%</td>
                    <td>{row.keyword_matching_percentage.toFixed(1)}%</td>
                    <td>
                      <span style={{ color: "#15803d", fontWeight: 600 }}>{row.matched_count}</span> /{" "}
                      <span style={{ color: "#b91c1c", fontWeight: 600 }}>{row.missing_count}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {comparison.version_comparison_deltas?.length > 0 && (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px", marginBottom: "16px" }}>
              <h3 style={{ margin: 0, fontSize: "15px" }}>Delta vs. Baseline ({comparison.version_comparison_deltas[0].baseline_label})</h3>
              {comparison.version_comparison_deltas.map((delta) => (
                <div key={delta.compared_analysis_id} className="card-subtle" style={{ fontSize: "13px" }}>
                  <div style={{ fontWeight: 600, marginBottom: "6px" }}>
                    {delta.compared_label}: Overall{" "}
                    <span style={{ color: delta.overall_score_delta >= 0 ? "#15803d" : "#b91c1c" }}>
                      {delta.overall_score_delta >= 0 ? `+${delta.overall_score_delta}` : delta.overall_score_delta}%
                    </span>{" "}
                    · Tech Skills{" "}
                    <span style={{ color: delta.technical_skills_delta >= 0 ? "#15803d" : "#b91c1c" }}>
                      {delta.technical_skills_delta >= 0 ? `+${delta.technical_skills_delta}` : delta.technical_skills_delta}%
                    </span>
                  </div>
                  <div>
                    <strong>Newly Matched:</strong>{" "}
                    {delta.newly_matched_keywords.join(", ") || "None"} |{" "}
                    <strong>Not Matched Here:</strong>{" "}
                    {delta.no_longer_matched_keywords.join(", ") || "None"}
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="grid-2">
            <div className="card-subtle">
              <div style={{ fontWeight: 600, fontSize: "14px", marginBottom: "8px" }}>
                Shared Matched Keywords ({comparison.shared_matched_keywords.length})
              </div>
              <div className="chip-list">
                {comparison.shared_matched_keywords.length > 0 ? (
                  comparison.shared_matched_keywords.map((kw) => (
                    <span key={kw} className="badge badge-green">
                      {kw}
                    </span>
                  ))
                ) : (
                  <span style={{ fontSize: "13px", color: "#64748b" }}>None in common</span>
                )}
              </div>
            </div>

            <div className="card-subtle">
              <div style={{ fontWeight: 600, fontSize: "14px", marginBottom: "8px" }}>
                Common Missing Keywords ({comparison.common_missing_keywords.length})
              </div>
              <div className="chip-list">
                {comparison.common_missing_keywords.length > 0 ? (
                  comparison.common_missing_keywords.map((kw) => (
                    <span key={kw} className="badge badge-red">
                      {kw}
                    </span>
                  ))
                ) : (
                  <span style={{ fontSize: "13px", color: "#15803d" }}>None in common</span>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Saved Matching Reports */}
      <div className="card">
        <h2 className="section-title">Saved Matching Reports ({history.length})</h2>
        {historyLoading ? (
          <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#475569" }}>
            <Loader2 size={16} className="animate-spin text-blue-600" />
            <span>Loading saved reports...</span>
          </div>
        ) : history.length === 0 ? (
          <p style={{ margin: 0, color: "#64748b" }}>
            No saved analyses yet. Run a resume-to-JD analysis to store your first report.
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: "40px" }}>Cmp</th>
                  <th style={{ width: "18%" }}>Job Title</th>
                  <th style={{ width: "20%" }}>Resume (Version)</th>
                  <th style={{ width: "92px" }}>Score</th>
                  <th style={{ width: "120px" }}>Mand / Tech</th>
                  <th style={{ width: "96px" }}>Match / Miss</th>
                  <th style={{ width: "90px" }}>Date</th>
                  <th style={{ width: "145px" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {history.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <input
                        type="checkbox"
                        aria-label={`Select ${item.job_title} for comparison`}
                        checked={selectedIds.includes(item.id)}
                        onChange={() => toggleSelect(item.id)}
                      />
                    </td>
                    <td style={{ fontWeight: 600, overflowWrap: "break-word" }}>{item.job_title}</td>
                    <td style={{ overflowWrap: "anywhere" }}>
                      {item.resume_file_name} ({item.resume_version_label || "v1"})
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          item.overall_score >= 75
                            ? "badge-green"
                            : item.overall_score >= 45
                            ? "badge-blue"
                            : "badge-amber"
                        }`}
                      >
                        {item.overall_score.toFixed(1)}%
                      </span>
                    </td>
                    <td style={{ fontSize: "13px", color: "#475569" }}>
                      Mand {(item.mandatory_coverage_pct || 0).toFixed(0)}% · Tech{" "}
                      {item.technical_skills_matching_percentage.toFixed(0)}%
                    </td>
                    <td style={{ fontSize: "13px" }}>
                      <span style={{ color: "#15803d", fontWeight: 600 }}>{item.matched_count}</span> /{" "}
                      <span style={{ color: "#b91c1c", fontWeight: 600 }}>{item.missing_count}</span>
                    </td>
                    <td style={{ fontSize: "13px", color: "#64748b" }}>
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <div className="table-actions">
                        <Link to={`/analyses/${item.id}`} className="btn btn-secondary btn-sm">
                          <Eye size={14} />
                          <span>View</span>
                        </Link>
                        <a
                          href={getAnalysisPdfUrl(item.id)}
                          className="btn btn-secondary btn-sm"
                          title="Download PDF"
                          download
                        >
                          <Download size={14} />
                        </a>
                        <button
                          type="button"
                          className="btn btn-danger-ghost"
                          title="Delete analysis"
                          onClick={() => handleDeleteAnalysis(item.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Uploaded Resumes */}
      <div className="card">
        <h2 className="section-title">
          <FileText size={18} color="#16a34a" />
          <span>Uploaded Resumes ({resumes.length})</span>
        </h2>
        {historyLoading ? (
          <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#475569" }}>
            <Loader2 size={16} className="animate-spin text-blue-600" />
            <span>Loading resumes...</span>
          </div>
        ) : resumes.length === 0 ? (
          <p style={{ margin: 0, color: "#64748b" }}>No resumes stored.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ minWidth: "170px" }}>File Name (Version)</th>
                  <th style={{ minWidth: "120px" }}>Format / Size</th>
                  <th style={{ minWidth: "180px" }}>Privacy-Masked Contact</th>
                  <th style={{ minWidth: "220px" }}>Detected Skills</th>
                  <th style={{ minWidth: "105px" }}>Uploaded</th>
                  <th style={{ minWidth: "135px" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {resumes.map((r) => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 600 }}>
                      {r.file_name} ({r.version_label || "v1"})
                    </td>
                    <td style={{ fontSize: "13px", color: "#475569" }}>
                      {r.file_type.toUpperCase()} · {(r.file_size_bytes / 1024).toFixed(1)} KB
                    </td>
                    <td style={{ fontSize: "13px", color: "#475569" }}>
                      {r.candidate_name_masked || "Candidate"}
                      {r.contact_email_masked ? ` · ${r.contact_email_masked}` : ""}
                    </td>
                    <td style={{ fontSize: "13px" }}>
                      {r.structured_data.technical_skills.slice(0, 5).join(", ") || "None"}
                      {r.structured_data.technical_skills.length > 5
                        ? ` (+${r.structured_data.technical_skills.length - 5})`
                        : ""}
                    </td>
                    <td style={{ fontSize: "13px", color: "#64748b" }}>
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() =>
                            setInspectedResume(inspectedResume?.id === r.id ? null : r)
                          }
                        >
                          {inspectedResume?.id === r.id ? "Hide Details" : "Inspect"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger-ghost"
                          title="Delete resume"
                          onClick={() => handleDeleteResume(r.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {inspectedResume && (
          <div className="card-subtle" style={{ marginTop: "16px" }}>
            <h3 style={{ margin: "0 0 10px", fontSize: "15px" }}>
              Resume Details: {inspectedResume.file_name} (Redacted Preview)
            </h3>
            <div style={{ fontSize: "13px", color: "#334155", marginBottom: "10px" }}>
              <strong>Technical Skills:</strong>{" "}
              {inspectedResume.structured_data.technical_skills.join(", ") || "None"} |{" "}
              <strong>Soft Skills:</strong>{" "}
              {inspectedResume.structured_data.soft_skills.join(", ") || "None"} |{" "}
              <strong>Estimated Experience:</strong>{" "}
              {inspectedResume.structured_data.total_experience_years ?? "Unavailable"} yrs
            </div>
            <pre
              style={{
                margin: 0,
                padding: "12px",
                backgroundColor: "#ffffff",
                border: "1px solid #e2e8f0",
                borderRadius: "8px",
                fontSize: "12px",
                whiteSpace: "pre-wrap",
                maxHeight: "220px",
                overflowY: "auto",
              }}
            >
              {inspectedResume.raw_text_preview}
            </pre>
          </div>
        )}
      </div>

      {/* Saved Job Descriptions */}
      <div className="card">
        <h2 className="section-title">
          <Briefcase size={18} color="#2563eb" />
          <span>Saved Job Descriptions ({jobDescriptions.length})</span>
        </h2>
        {historyLoading ? (
          <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "#475569" }}>
            <Loader2 size={16} className="animate-spin text-blue-600" />
            <span>Loading job descriptions...</span>
          </div>
        ) : jobDescriptions.length === 0 ? (
          <p style={{ margin: 0, color: "#64748b" }}>No job descriptions stored.</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ minWidth: "180px" }}>Job Title</th>
                  <th style={{ minWidth: "130px" }}>Company</th>
                  <th style={{ minWidth: "220px" }}>Required Skills</th>
                  <th style={{ minWidth: "105px" }}>Created</th>
                  <th style={{ minWidth: "220px" }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {jobDescriptions.map((jd) => (
                  <tr key={jd.id}>
                    <td style={{ fontWeight: 600 }}>{jd.title}</td>
                    <td style={{ fontSize: "13px", color: "#475569" }}>
                      {jd.company_name || "—"}
                    </td>
                    <td style={{ fontSize: "13px" }}>
                      {(jd.structured_data?.required_technical_skills || []).slice(0, 5).join(", ") || "None"}
                      {(jd.structured_data?.required_technical_skills || []).length > 5
                        ? ` (+${jd.structured_data.required_technical_skills.length - 5})`
                        : ""}
                    </td>
                    <td style={{ fontSize: "13px", color: "#64748b" }}>
                      {new Date(jd.created_at).toLocaleDateString()}
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-secondary btn-sm"
                          onClick={() => setInspectedJd(inspectedJd?.id === jd.id ? null : jd)}
                        >
                          {inspectedJd?.id === jd.id ? "Hide" : "Inspect"}
                        </button>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => navigate("/analyze", { state: { jdId: jd.id } })}
                        >
                          Use in Analysis
                        </button>
                        <button
                          type="button"
                          className="btn btn-danger-ghost"
                          title="Delete job description"
                          onClick={() => handleDeleteJd(jd.id)}
                        >
                          <Trash2 size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {inspectedJd && (
          <div className="card-subtle" style={{ marginTop: "16px" }}>
            <h3 style={{ margin: "0 0 10px", fontSize: "15px" }}>
              Job Description: {inspectedJd.title}
              {inspectedJd.company_name ? ` (${inspectedJd.company_name})` : ""}
            </h3>
            <pre
              style={{
                margin: 0,
                padding: "12px",
                backgroundColor: "#ffffff",
                border: "1px solid #e2e8f0",
                borderRadius: "8px",
                fontSize: "12px",
                whiteSpace: "pre-wrap",
                maxHeight: "220px",
                overflowY: "auto",
              }}
            >
              {inspectedJd.raw_text}
            </pre>
          </div>
        )}
      </div>
    </div>
  );
}
