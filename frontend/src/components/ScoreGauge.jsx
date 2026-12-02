import React from "react";

export default function ScoreGauge({ score, label = "Estimated Compatibility" }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (clamped / 100) * circumference;

  let strokeColor = "#2563eb";
  let bandLabel = "Moderate Compatibility";
  let badgeClass = "badge-blue";

  if (clamped >= 75) {
    strokeColor = "#16a34a";
    bandLabel = "Strong Compatibility";
    badgeClass = "badge-green";
  } else if (clamped < 45) {
    strokeColor = "#d97706";
    bandLabel = "Low Compatibility";
    badgeClass = "badge-amber";
  }

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: "8px",
      }}
    >
      <div style={{ position: "relative", width: "148px", height: "148px" }}>
        <svg
          width="148"
          height="148"
          viewBox="0 0 148 148"
          role="img"
          aria-label={`${label}: ${clamped.toFixed(1)}%`}
        >
          <circle
            cx="74"
            cy="74"
            r={radius}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="12"
          />
          <circle
            cx="74"
            cy="74"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={dashOffset}
            transform="rotate(-90 74 74)"
          />
        </svg>
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            padding: "0 12px",
          }}
        >
          <span style={{ fontSize: "26px", fontWeight: 700, color: "#0f172a", lineHeight: 1.1 }}>
            {clamped.toFixed(1)}%
          </span>
          <span style={{ fontSize: "11px", color: "#64748b", marginTop: "3px", lineHeight: 1.2 }}>
            {label}
          </span>
        </div>
      </div>
      <span className={`badge ${badgeClass}`}>{bandLabel}</span>
      <span style={{ fontSize: "11px", color: "#64748b", textAlign: "center" }}>
        Estimated score · Not an official ATS score
      </span>
    </div>
  );
}
