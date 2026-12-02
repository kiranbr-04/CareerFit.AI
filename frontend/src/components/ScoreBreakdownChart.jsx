import React from "react";
import { Calculator, Info } from "lucide-react";

const COMPONENT_LABELS = {
  technical_skills: "Technical Skills",
  tools_and_technologies: "Tools & Technologies",
  education: "Education",
  experience: "Experience",
  other_requirements: "Other Requirements",
  required_qualifications: "Required Qualifications",
  preferred_qualifications: "Preferred Qualifications",
  responsibilities: "Responsibilities",
  keyword_coverage: "Keyword Coverage",
};

export default function ScoreBreakdownChart({ scoreBreakdown }) {
  if (!scoreBreakdown || !scoreBreakdown.components) {
    return null;
  }

  const entries = Object.entries(scoreBreakdown.components);

  return (
    <div className="card-subtle" style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
        <h3 className="section-title" style={{ margin: 0, fontSize: "16px" }}>
          <Calculator size={17} color="#2563eb" />
          <span>{scoreBreakdown.score_label || "Estimated Resume-to-Job Compatibility Score"} — Breakdown</span>
        </h3>
        <span className="badge badge-blue">Transparent Weighted Formula</span>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        {entries.map(([key, detail]) => {
          const fillClass =
            detail.score >= 70
              ? "progress-fill-green"
              : detail.score >= 45
              ? "progress-fill-blue"
              : "progress-fill-amber";

          return (
            <div key={key}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "baseline",
                  gap: "12px",
                  marginBottom: "4px",
                  flexWrap: "wrap",
                }}
              >
                <span style={{ fontWeight: 600, fontSize: "14px", color: "#0f172a" }}>
                  {COMPONENT_LABELS[key] || key}
                </span>
                <span style={{ fontSize: "13px", color: "#475569" }}>
                  <strong>{detail.score.toFixed(1)}%</strong> × weight{" "}
                  {(detail.weight * 100).toFixed(0)}% ={" "}
                  <strong style={{ color: "#2563eb" }}>
                    +{detail.weighted_contribution.toFixed(2)} pts
                  </strong>
                </span>
              </div>
              <div className="progress-track">
                <div
                  className={fillClass}
                  style={{ width: `${Math.max(0, Math.min(100, detail.score))}%` }}
                />
              </div>
              <p style={{ margin: "4px 0 0", fontSize: "12px", color: "#64748b" }}>
                {detail.description}
              </p>
            </div>
          );
        })}
      </div>

      {scoreBreakdown.methodology_notes?.length > 0 && (
        <div
          style={{
            backgroundColor: "#ffffff",
            border: "1px solid #e2e8f0",
            borderRadius: "8px",
            padding: "12px 14px",
          }}
        >
          <div style={{ fontWeight: 600, fontSize: "13px", marginBottom: "6px" }}>
            How This Score Was Calculated
          </div>
          <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "13px", color: "#475569" }}>
            {scoreBreakdown.methodology_notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </div>
      )}

      <div
        style={{
          backgroundColor: "#ffffff",
          border: "1px solid #e2e8f0",
          borderRadius: "8px",
          padding: "10px 12px",
          fontSize: "12px",
          color: "#334155",
          fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
          overflowX: "auto",
        }}
      >
        {scoreBreakdown.formula_explanation}
      </div>

      <div className="alert alert-info" style={{ fontSize: "13px" }}>
        <Info size={16} style={{ flexShrink: 0, marginTop: "2px" }} />
        <span>{scoreBreakdown.disclaimer}</span>
      </div>
    </div>
  );
}
