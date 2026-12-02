import React, { useEffect } from "react";
import { Link } from "react-router-dom";
import {
  ArrowRight,
  BarChart3,
  Briefcase,
  CheckCircle2,
  ClipboardList,
  FileSearch,
  FileText,
  History,
  ShieldCheck,
  SlidersHorizontal,
} from "lucide-react";
import { useAnalysis } from "../context/AnalysisContext";

export default function HomePage() {
  const { history, resumes, jobDescriptions, historyLoading, refreshHistory, user } = useAnalysis();
  const latestItem = history[0] || null;

  useEffect(() => {
    refreshHistory().catch(() => {});
  }, [refreshHistory, user?.id]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      {/* Hero Banner */}
      <section className="card" style={{ padding: "28px 26px" }}>
        <div style={{ maxWidth: "780px" }}>
          <span className="badge badge-blue" style={{ marginBottom: "12px" }}>
            Transparent &amp; Evidence-Grounded Matching
          </span>
          <h1
            style={{
              margin: "0 0 12px",
              fontSize: "28px",
              lineHeight: 1.25,
              fontWeight: 700,
              color: "#0f172a",
            }}
          >
            Analyze Resume Alignment Against Real Job Requirements — Without Guesswork
          </h1>
          <p style={{ margin: "0 0 22px", fontSize: "15px", color: "#475569", lineHeight: 1.6 }}>
            Upload your resume in PDF or DOCX format and paste any target job description.
            CareerFit.AI computes a deterministic, explainable compatibility score across matched
            keywords, technical skills, education, and semantic context stored in PostgreSQL.
          </p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "10px" }}>
            <Link to="/analyze" className="btn btn-primary">
              <span>Analyze My Resume</span>
              <ArrowRight size={16} />
            </Link>
            <Link to="/results" className="btn btn-secondary">
              <ClipboardList size={16} />
              <span>Open Latest Report</span>
            </Link>
            <Link to="/history" className="btn btn-secondary">
              <History size={16} />
              <span>View Analysis History</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Live PostgreSQL Activity Summary */}
      <section className="card" style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
          <div>
            <h2 className="section-title" style={{ margin: 0 }}>
              <BarChart3 size={18} color="#2563eb" />
              <span>Your Analysis Activity</span>
            </h2>
            <p style={{ margin: "4px 0 0", fontSize: "13.5px", color: "#64748b" }}>
              Live summary retrieved from your PostgreSQL workspace.
            </p>
          </div>
          <Link to="/analyze" className="btn btn-secondary btn-sm">
            <span>New Resume Check</span>
            <ArrowRight size={14} />
          </Link>
        </div>

        <div className="grid-4">
          <Link
            to="/results"
            className="card-subtle"
            style={{ display: "flex", flexDirection: "column", gap: "6px", textDecoration: "none", color: "inherit" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: "12px", fontWeight: 600, color: "#64748b" }}>Latest Compatibility</span>
              <ClipboardList size={16} color="#2563eb" />
            </div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#0f172a" }}>
              {historyLoading ? "—" : latestItem ? `${latestItem.overall_score.toFixed(1)}%` : "None"}
            </div>
            <div style={{ fontSize: "12.5px", color: "#2563eb", fontWeight: 500 }}>
              {latestItem ? `${latestItem.job_title} · Open report →` : "Run an analysis to generate →"}
            </div>
          </Link>

          <Link
            to="/history"
            className="card-subtle"
            style={{ display: "flex", flexDirection: "column", gap: "6px", textDecoration: "none", color: "inherit" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: "12px", fontWeight: 600, color: "#64748b" }}>Saved Analyses</span>
              <History size={16} color="#16a34a" />
            </div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#0f172a" }}>
              {historyLoading ? "—" : history.length}
            </div>
            <div style={{ fontSize: "12.5px", color: "#15803d", fontWeight: 500 }}>
              Browse all reports →
            </div>
          </Link>

          <Link
            to="/history"
            className="card-subtle"
            style={{ display: "flex", flexDirection: "column", gap: "6px", textDecoration: "none", color: "inherit" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: "12px", fontWeight: 600, color: "#64748b" }}>Uploaded Resumes</span>
              <FileText size={16} color="#2563eb" />
            </div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#0f172a" }}>
              {historyLoading ? "—" : resumes.length}
            </div>
            <div style={{ fontSize: "12.5px", color: "#2563eb", fontWeight: 500 }}>
              Manage stored resumes →
            </div>
          </Link>

          <Link
            to="/history"
            className="card-subtle"
            style={{ display: "flex", flexDirection: "column", gap: "6px", textDecoration: "none", color: "inherit" }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontSize: "12px", fontWeight: 600, color: "#64748b" }}>Saved Job Descriptions</span>
              <Briefcase size={16} color="#16a34a" />
            </div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#0f172a" }}>
              {historyLoading ? "—" : jobDescriptions.length}
            </div>
            <div style={{ fontSize: "12.5px", color: "#15803d", fontWeight: 500 }}>
              Reuse target roles →
            </div>
          </Link>
        </div>

        {latestItem && (
          <div
            className="card-subtle"
            style={{
              display: "flex",
              flexWrap: "wrap",
              alignItems: "center",
              justifyContent: "space-between",
              gap: "12px",
            }}
          >
            <div style={{ minWidth: 0 }}>
              <div style={{ fontSize: "12px", fontWeight: 600, color: "#64748b" }}>
                Most Recent Saved Report · {new Date(latestItem.created_at).toLocaleString()}
              </div>
              <div style={{ fontSize: "15px", fontWeight: 600, color: "#0f172a", marginTop: "2px" }}>
                {latestItem.job_title} — {latestItem.resume_file_name} ({latestItem.resume_version_label || "v1"})
              </div>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
              <span
                className={`badge ${
                  latestItem.overall_score >= 75
                    ? "badge-green"
                    : latestItem.overall_score >= 45
                    ? "badge-blue"
                    : "badge-amber"
                }`}
              >
                {latestItem.overall_score.toFixed(1)}% Match
              </span>
              <Link to={`/analyses/${latestItem.id}`} className="btn btn-primary btn-sm">
                <span>View Report</span>
                <ArrowRight size={14} />
              </Link>
            </div>
          </div>
        )}
      </section>

      {/* Core Capabilities */}
      <section className="grid-3">
        <div className="card">
          <div style={{ marginBottom: "10px", color: "#2563eb" }}>
            <FileSearch size={22} />
          </div>
          <h2 style={{ margin: "0 0 8px", fontSize: "17px", fontWeight: 600 }}>
            Structured Resume &amp; JD Parsing
          </h2>
          <p style={{ margin: 0, fontSize: "14px", color: "#475569" }}>
            Extracts text from PDF and DOCX resumes into skills, education, work history,
            internships, projects, and certifications while categorizing mandatory vs. preferred
            job requirements.
          </p>
        </div>

        <div className="card">
          <div style={{ marginBottom: "10px", color: "#16a34a" }}>
            <BarChart3 size={22} />
          </div>
          <h2 style={{ margin: "0 0 8px", fontSize: "17px", fontWeight: 600 }}>
            Evidence-Backed Compatibility
          </h2>
          <p style={{ margin: 0, fontSize: "14px", color: "#475569" }}>
            Combines exact matching, normalized skill aliases, TF-IDF similarity, Sentence
            Transformer embeddings, technical skill coverage, and structured education comparison.
          </p>
        </div>

        <div className="card">
          <div style={{ marginBottom: "10px", color: "#2563eb" }}>
            <ShieldCheck size={22} />
          </div>
          <h2 style={{ margin: "0 0 8px", fontSize: "17px", fontWeight: 600 }}>
            Evidence-Only &amp; Privacy-First
          </h2>
          <p style={{ margin: 0, fontSize: "14px", color: "#475569" }}>
            Never invents candidate skills or treats semantic similarity as proof of a skill.
            Private contact fields are masked and uploaded files are never exposed publicly.
          </p>
        </div>
      </section>

      {/* Workflow Steps */}
      <section className="card">
        <h2 className="section-title">
          <SlidersHorizontal size={18} color="#16a34a" />
          <span>How the Matching Report Works</span>
        </h2>
        <div className="grid-2" style={{ gap: "14px" }}>
          {[
            {
              text: "Upload a PDF or DOCX resume (or reuse a previously parsed resume from your history).",
              to: "/analyze",
              cta: "Go to Resume Analysis",
            },
            {
              text: "Paste the full target job description, including mandatory and preferred qualifications.",
              to: "/analyze",
              cta: "Run Matching Check",
            },
            {
              text: "Review exact matches, normalized skill aliases, missing keywords, and education equivalence.",
              to: "/results",
              cta: "View Latest Report",
            },
            {
              text: "Save and compare multiple job description analyses side-by-side in PostgreSQL.",
              to: "/history",
              cta: "Open Analysis History",
            },
          ].map((step, index) => (
            <div key={step.text} className="card-subtle" style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
              <CheckCircle2 size={18} color="#16a34a" style={{ flexShrink: 0, marginTop: "2px" }} />
              <div style={{ fontSize: "14px", color: "#334155", display: "flex", flexDirection: "column", gap: "6px" }}>
                <div>
                  <strong>Step {index + 1}:</strong> {step.text}
                </div>
                <Link to={step.to} style={{ fontSize: "13px", fontWeight: 600, color: "#2563eb" }}>
                  {step.cta} →
                </Link>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
