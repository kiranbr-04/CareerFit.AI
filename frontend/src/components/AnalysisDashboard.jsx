import React, { useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  FileText,
  GitCompare,
  GraduationCap,
  Layers,
  ShieldCheck,
  Wrench,
  XCircle,
} from "lucide-react";
import ScoreGauge from "./ScoreGauge";
import { getAnalysisPdfUrl } from "../services/api";

function StatusBadge({ status }) {
  if (status === "meets_or_exceeds" || status === "meets_requirement") {
    return <span className="badge badge-green">Equivalent</span>;
  }
  if (status === "partial_match") {
    return <span className="badge badge-blue">Related</span>;
  }
  if (status === "not_specified_in_jd") {
    return <span className="badge badge-amber">Needs Verification</span>;
  }
  if (status === "unavailable_in_resume") {
    return <span className="badge badge-red">Missing</span>;
  }
  return <span className="badge badge-amber">Uncertain</span>;
}

function EduEvalBadge({ status }) {
  const normalized = (status || "").trim().toLowerCase();
  if (normalized === "exact match") {
    return <span className="badge badge-green">Exact Match</span>;
  }
  if (normalized === "equivalent") {
    return <span className="badge badge-green">Equivalent</span>;
  }
  if (normalized.startsWith("related")) {
    return (
      <span className="badge badge-blue" title={status}>
        Related
      </span>
    );
  }
  if (normalized === "needs verification") {
    return <span className="badge badge-amber">Needs Verification</span>;
  }
  if (normalized === "not automatically equivalent" || normalized === "uncertain") {
    return (
      <span className="badge badge-amber" title={status}>
        Uncertain
      </span>
    );
  }
  if (normalized === "missing" || normalized.includes("not found") || normalized.includes("gap")) {
    return (
      <span className="badge badge-red" title={status}>
        Missing
      </span>
    );
  }
  return (
    <span className="badge badge-red" title={status}>
      {status || "Missing"}
    </span>
  );
}

function ExplainCell({ text }) {
  const [expanded, setExpanded] = useState(false);
  const content = text || "No additional details recorded.";
  const isLong = content.length > 140;

  if (!isLong) {
    return <span style={{ fontSize: "13px", color: "#475569", lineHeight: 1.5 }}>{content}</span>;
  }

  return (
    <div style={{ fontSize: "13px", color: "#475569", lineHeight: 1.5 }} title={content}>
      <span>{expanded ? content : `${content.slice(0, 140).trimEnd()}...`}</span>{" "}
      <button
        type="button"
        className="link-inline-btn"
        onClick={() => setExpanded((prev) => !prev)}
      >
        {expanded ? "Show less" : "Show more"}
      </button>
    </div>
  );
}

export default function AnalysisDashboard({ analysis }) {
  const [showSystemDetails, setShowSystemDetails] = useState(false);

  if (!analysis) {
    return null;
  }

  const {
    id,
    overall_score,
    mandatory_coverage_pct = 0,
    preferred_coverage_pct = 0,
    education_comparison = {},
    skill_category_breakdown = [],
    keyword_analysis = {},
    matched_keywords = [],
    missing_keywords = [],
    resume_only_keywords = [],
    semantic_matches = [],
    requirement_matches = [],
    llm_structured_output,
    explanation_summary,
    explanation_source,
    resume,
    job_description,
    created_at,
  } = analysis;

  const reqStatus = keyword_analysis.requirement_status_summary || {};
  const totalRequirements = requirement_matches.length;
  const totalMatchedReqs =
    reqStatus.matched ??
    requirement_matches.filter((r) => ["Exact match", "Equivalent skill"].includes(r.match_classification)).length;
  const totalRelatedReqs =
    reqStatus.related ??
    requirement_matches.filter((r) => r.match_classification === "Related skill").length;
  const totalVerifyReqs =
    (reqStatus.insufficient_evidence ?? 0) + (reqStatus.uncertain ?? 0) ||
    requirement_matches.filter((r) =>
      ["Mentioned but insufficient evidence", "Uncertain"].includes(r.match_classification)
    ).length;
  const totalMissingReqs =
    reqStatus.missing ??
    requirement_matches.filter((r) => r.match_classification === "Missing").length;

  const skillsSummary = keyword_analysis.skills_summary || {};
  const techMatchedItems = matched_keywords.filter((m) =>
    ["technical_skill", "tool_technology"].includes(m.category)
  );
  const demonstratedSkills =
    skillsSummary.matched_skills ||
    techMatchedItems
      .filter((m) => ["Exact match", "Equivalent skill"].includes(m.match_classification))
      .map((m) => m.keyword);
  const verifySkills =
    skillsSummary.skills_requiring_verification ||
    techMatchedItems
      .filter((m) => m.match_classification === "Mentioned but insufficient evidence")
      .map((m) => m.keyword);
  const missingTechItems = missing_keywords.filter((m) =>
    ["technical_skill", "tool_technology"].includes(m.category)
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      {/* Quick Section Jump Navigation */}
      <div
        className="card"
        style={{
          padding: "12px 18px",
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "12px",
        }}
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
          <a href="#sec-overall" className="btn btn-secondary btn-sm">A. Overall</a>
          <a href="#sec-skills" className="btn btn-secondary btn-sm">B. Skills</a>
          <a href="#sec-education" className="btn btn-secondary btn-sm">C. Education</a>
        </div>
        <a href={getAnalysisPdfUrl(id)} className="btn btn-primary btn-sm" download>
          <Download size={14} />
          <span>Download PDF Report</span>
        </a>
      </div>

      {/* SECTION A: OVERALL ANALYSIS */}
      <section id="sec-overall" className="card" style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "24px", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ flex: "1 1 400px" }}>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginBottom: "10px" }}>
              <span className="badge badge-blue">Section A · Overall Analysis</span>
              <span className="badge badge-neutral badge-meta">Target Role: {job_description?.title || "Job Description"}</span>
              <span className="badge badge-neutral badge-meta">
                Resume: {resume?.file_name} ({resume?.version_label || "v1"})
              </span>
              <span className="badge badge-neutral badge-meta">{new Date(created_at).toLocaleString()}</span>
            </div>
            <h2 style={{ margin: "0 0 8px", fontSize: "21px", fontWeight: 700, color: "#0f172a" }}>
              Estimated Resume-to-Job Compatibility Report
            </h2>
            <p style={{ margin: 0, color: "#334155", fontSize: "14px", lineHeight: 1.6 }}>
              {explanation_summary}
            </p>
            <div style={{ marginTop: "8px", fontSize: "12px", color: "#64748b" }}>
              Explanation engine:{" "}
              <strong>
                {explanation_source === "llm_structured"
                  ? "Structured LLM (validated & grounded)"
                  : "Deterministic Explainability Engine"}
              </strong>
            </div>
          </div>

          <div
            style={{
              padding: "14px 22px",
              borderRadius: "12px",
              backgroundColor: "#f8fafc",
              border: "1px solid #e2e8f0",
            }}
          >
            <ScoreGauge score={overall_score} label="Estimated Compatibility" />
          </div>
        </div>

        {/* Summary Counters */}
        <div className="grid-4">
          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#64748b", fontWeight: 600 }}>Requirements Detected</div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#0f172a", margin: "4px 0" }}>
              {totalRequirements}
            </div>
            <div style={{ fontSize: "12px", color: "#64748b" }}>
              Mandatory cov: {mandatory_coverage_pct.toFixed(1)}% · Preferred: {preferred_coverage_pct.toFixed(1)}%
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#15803d", fontWeight: 600 }}>Matched Requirements</div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#16a34a", margin: "4px 0" }}>
              {totalMatchedReqs}
            </div>
            <div style={{ fontSize: "12px", color: "#64748b" }}>
              Exact &amp; equivalent skill matches
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#1d4ed8", fontWeight: 600 }}>Related / Verification</div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#2563eb", margin: "4px 0" }}>
              {totalRelatedReqs + totalVerifyReqs}
            </div>
            <div style={{ fontSize: "12px", color: "#64748b" }}>
              {totalRelatedReqs} related · {totalVerifyReqs} need verification
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#b91c1c", fontWeight: 600 }}>Not Found in Resume</div>
            <div style={{ fontSize: "24px", fontWeight: 700, color: "#dc2626", margin: "4px 0" }}>
              {totalMissingReqs}
            </div>
            <div style={{ fontSize: "12px", color: "#64748b" }}>
              Absent from uploaded document
            </div>
          </div>
        </div>
      </section>

      {/* SECTION B: SKILLS ANALYSIS */}
      <section id="sec-skills" className="card" style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
          <h2 className="section-title" style={{ margin: 0, fontSize: "19px" }}>
            <Wrench size={19} color="#2563eb" />
            <span>Section B · Skills Analysis</span>
          </h2>
          <span className="badge badge-neutral badge-meta">
            {demonstratedSkills.length} demonstrated · {semantic_matches.length} related · {verifySkills.length} verify · {missingTechItems.length} not found
          </span>
        </div>

        <div className="grid-2">
          {/* Matched Skills */}
          <div className="card-subtle">
            <h3 style={{ margin: "0 0 10px", fontSize: "15px", display: "flex", alignItems: "center", gap: "6px", color: "#15803d" }}>
              <CheckCircle2 size={16} />
              <span>Matched Skills with Supporting Evidence ({demonstratedSkills.length})</span>
            </h3>
            <div className="chip-list">
              {demonstratedSkills.length > 0 ? (
                techMatchedItems
                  .filter((m) => ["Exact match", "Equivalent skill"].includes(m.match_classification))
                  .map((m) => (
                    <span key={m.keyword} className={`badge badge-meta ${m.match_classification === "Exact match" ? "badge-green" : "badge-blue"}`}>
                      {m.keyword} · {m.match_classification === "Exact match" ? "Exact" : "Equivalent"} ({m.source_section || "resume"})
                    </span>
                  ))
              ) : (
                <span style={{ fontSize: "13px", color: "#64748b" }}>
                  No technical skills with project, internship, or work-experience evidence were detected.
                </span>
              )}
            </div>
          </div>

          {/* Skills Requiring Verification */}
          <div className="card-subtle">
            <h3 style={{ margin: "0 0 10px", fontSize: "15px", display: "flex", alignItems: "center", gap: "6px", color: "#b45309" }}>
              <AlertTriangle size={16} />
              <span>Skills Requiring Verification ({verifySkills.length})</span>
            </h3>
            <p style={{ margin: "0 0 8px", fontSize: "12.5px", color: "#64748b" }}>
              Listed only in the Skills section, coursework, or unclear context — lower evidence strength than project/work demonstration.
            </p>
            <div className="chip-list">
              {verifySkills.length > 0 ? (
                verifySkills.map((sk) => (
                  <span key={sk} className="badge badge-amber">
                    {sk}
                  </span>
                ))
              ) : (
                <span style={{ fontSize: "13px", color: "#64748b" }}>No skills flagged for verification.</span>
              )}
            </div>
          </div>

          {/* Related Skills (Non-Equivalent) */}
          <div className="card-subtle">
            <h3 style={{ margin: "0 0 10px", fontSize: "15px", display: "flex", alignItems: "center", gap: "6px", color: "#1d4ed8" }}>
              <GitCompare size={16} strokeWidth={2} />
              <span>Related Skills — Distinct Technologies ({semantic_matches.length})</span>
            </h3>
            <p style={{ margin: "0 0 8px", fontSize: "12.5px", color: "#64748b" }}>
              Related technologies detected in the resume (e.g., Flask vs FastAPI, MySQL vs PostgreSQL). Never counted as exact matches.
            </p>
            {semantic_matches.length > 0 ? (
              <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                {semantic_matches.map((sm) => (
                  <div
                    key={`${sm.jd_term}-${sm.resume_term}`}
                    style={{
                      fontSize: "13px",
                      backgroundColor: "#ffffff",
                      border: "1px solid #e2e8f0",
                      borderRadius: "6px",
                      padding: "8px 10px",
                    }}
                  >
                    <strong>JD: {sm.jd_term}</strong> ↔ Resume: <strong>{sm.resume_term}</strong>{" "}
                    <span className="badge badge-blue" style={{ marginLeft: "4px" }}>{sm.similarity.toFixed(0)}%</span>
                    <div style={{ fontSize: "12px", color: "#475569", marginTop: "3px" }}>{sm.disclaimer}</div>
                  </div>
                ))}
              </div>
            ) : (
              <span style={{ fontSize: "13px", color: "#64748b" }}>No related-only substitutes detected.</span>
            )}
          </div>

          {/* Missing Skills (Not found in resume) */}
          <div className="card-subtle">
            <h3 style={{ margin: "0 0 10px", fontSize: "15px", display: "flex", alignItems: "center", gap: "6px", color: "#b91c1c" }}>
              <XCircle size={16} />
              <span>Missing Skills — Not Found in Resume ({missingTechItems.length})</span>
            </h3>
            <p style={{ margin: "0 0 8px", fontSize: "12.5px", color: "#64748b" }}>
              "Not found" means the skill was not detected in the uploaded resume text, not that the candidate definitely lacks it.
            </p>
            <div className="chip-list">
              {missingTechItems.length > 0 ? (
                missingTechItems.map((m) => (
                  <span key={m.keyword} className="badge badge-red badge-meta">
                    {m.keyword} ({m.requirement_level})
                  </span>
                ))
              ) : (
                <span style={{ fontSize: "13px", color: "#15803d" }}>All JD technical skills were detected in the resume.</span>
              )}
            </div>
          </div>
        </div>

        {/* Category-by-Category Breakdown */}
        {skill_category_breakdown.some((c) => c.jd_skills.length > 0 || c.resume_skills.length > 0) && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: "18%", minWidth: "150px" }}>Skill Category</th>
                  <th style={{ width: "10%", minWidth: "90px" }}>Coverage</th>
                  <th style={{ width: "26%", minWidth: "190px" }}>Demonstrated (Work / Project / Intern)</th>
                  <th style={{ width: "22%", minWidth: "160px" }}>Skills-Only Mentions</th>
                  <th style={{ width: "24%", minWidth: "170px" }}>Not Found in Resume</th>
                </tr>
              </thead>
              <tbody>
                {skill_category_breakdown
                  .filter((c) => c.jd_skills.length > 0 || c.resume_skills.length > 0)
                  .map((cat) => (
                    <tr key={cat.category_key}>
                      <td style={{ fontWeight: 600 }}>{cat.category_label}</td>
                      <td>
                        <span className="badge badge-blue">{cat.coverage_pct.toFixed(0)}%</span>
                      </td>
                      <td style={{ fontSize: "13px", color: "#15803d" }}>
                        {(cat.demonstrated_skills || []).join(", ") || "—"}
                      </td>
                      <td style={{ fontSize: "13px", color: "#b45309" }}>
                        {(cat.skills_only_mentions || []).join(", ") || "—"}
                      </td>
                      <td style={{ fontSize: "13px", color: "#b91c1c" }}>
                        {(cat.missing_skills || []).join(", ") || "None"}
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        )}

        {resume_only_keywords.length > 0 && (
          <div className="card-subtle">
            <div style={{ fontSize: "13px", fontWeight: 600, marginBottom: "6px", color: "#334155" }}>
              Additional Skills &amp; Keywords Detected in Resume Only ({resume_only_keywords.length})
            </div>
            <div className="chip-list">
              {resume_only_keywords.slice(0, 20).map((kw) => (
                <span key={kw} className="badge badge-neutral">{kw}</span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* SECTION C: EDUCATION ANALYSIS */}
      <section id="sec-education" className="card" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "10px" }}>
          <h2 className="section-title" style={{ margin: 0, fontSize: "19px" }}>
            <GraduationCap size={19} color="#16a34a" />
            <span>Section C · Education Analysis</span>
          </h2>
          <StatusBadge status={education_comparison.status} />
        </div>

        <div className="grid-4">
          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#64748b", fontWeight: 600 }}>Resume Qualification</div>
            <div style={{ fontSize: "14px", fontWeight: 600, color: "#0f172a", marginTop: "4px" }}>
              {(education_comparison.candidate_qualifications || []).join(", ") || "Not detected in resume"}
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#64748b", fontWeight: 600 }}>Required Qualification</div>
            <div style={{ fontSize: "14px", fontWeight: 600, color: "#0f172a", marginTop: "4px" }}>
              {[
                ...(education_comparison.required_qualifications || []),
                ...(education_comparison.preferred_qualifications || []).map((q) => `${q} (Preferred)`),
              ].join(", ") || "Not specified in JD"}
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#64748b", fontWeight: 600 }}>Qualification-Level Compatibility</div>
            <div style={{ fontSize: "13.5px", fontWeight: 600, color: "#2563eb", marginTop: "4px" }}>
              {education_comparison.qualification_level_compatibility || "Not evaluated"}
            </div>
          </div>

          <div className="card-subtle">
            <div style={{ fontSize: "12px", color: "#64748b", fontWeight: 600 }}>Specialization Compatibility</div>
            <div style={{ fontSize: "13.5px", fontWeight: 600, color: "#16a34a", marginTop: "4px" }}>
              {education_comparison.specialization_compatibility || "Not evaluated"}
            </div>
          </div>
        </div>

        <p style={{ margin: 0, fontSize: "14px", color: "#334155" }}>{education_comparison.summary}</p>

        {education_comparison.requirement_evaluations?.length > 0 && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th style={{ width: "22%", minWidth: "170px" }}>Resume Qualification</th>
                  <th style={{ width: "26%", minWidth: "190px" }}>Required Qualification</th>
                  <th style={{ width: "14%", minWidth: "130px" }}>Match Status</th>
                  <th style={{ width: "38%", minWidth: "240px" }}>Explanation</th>
                </tr>
              </thead>
              <tbody>
                {education_comparison.requirement_evaluations.map((ev, i) => (
                  <tr key={i}>
                    <td style={{ fontWeight: 500, color: "#0f172a" }}>
                      {ev.resume_qualification || "Not detected in resume"}
                    </td>
                    <td>
                      <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-start", gap: "6px" }}>
                        <span style={{ fontWeight: 600, color: "#0f172a" }}>{ev.jd_requirement}</span>
                        {ev.importance_level && (
                          <span className="badge badge-neutral" style={{ textTransform: "capitalize" }}>
                            {ev.importance_level}
                          </span>
                        )}
                      </div>
                    </td>
                    <td style={{ whiteSpace: "nowrap" }}>
                      <EduEvalBadge status={ev.status} />
                    </td>
                    <td>
                      <ExplainCell text={ev.explanation} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Collapsible Parsed Metadata */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "10px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "8px", fontWeight: 600, fontSize: "15px" }}>
            <ShieldCheck size={17} color="#16a34a" />
            <span>Privacy Protection &amp; Parsed Resume Metadata</span>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => setShowSystemDetails((v) => !v)}
          >
            {showSystemDetails ? "Hide Details" : "Show Details"}
          </button>
        </div>

        {showSystemDetails && (
          <div style={{ marginTop: "16px", display: "flex", flexDirection: "column", gap: "16px" }}>
            <div className="grid-2">
              <div className="card-subtle">
                <h4 style={{ margin: "0 0 8px", fontSize: "14px", display: "flex", alignItems: "center", gap: "6px" }}>
                  <FileText size={15} color="#2563eb" />
                  <span>Parsed Resume Summary</span>
                </h4>
                <div style={{ fontSize: "13px", display: "flex", flexDirection: "column", gap: "6px" }}>
                  <div>
                    <strong>File:</strong> {resume.file_name} ({resume.file_type.toUpperCase()}, {resume.structured_data.layout_mode})
                  </div>
                  <div>
                    <strong>Candidate (masked):</strong> {resume.candidate_name_masked || "Not detected"} |{" "}
                    <strong>Email:</strong> {resume.contact_email_masked || "Not detected"}
                  </div>
                  <div>
                    <strong>Sections Detected:</strong> {(resume.structured_data.sections_detected || []).join(", ") || "General"}
                  </div>
                </div>
              </div>

              <div className="card-subtle">
                <h4 style={{ margin: "0 0 8px", fontSize: "14px", display: "flex", alignItems: "center", gap: "6px" }}>
                  <Layers size={15} color="#16a34a" />
                  <span>Insufficient-Evidence Warnings</span>
                </h4>
                {llm_structured_output?.insufficient_evidence_warnings?.length > 0 ? (
                  <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "13px", color: "#b45309" }}>
                    {llm_structured_output.insufficient_evidence_warnings.map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                ) : (
                  <p style={{ margin: 0, fontSize: "13px", color: "#475569" }}>
                    No insufficient-evidence warnings flagged.
                  </p>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
