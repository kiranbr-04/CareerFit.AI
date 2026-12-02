import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import ScoreGauge from "./ScoreGauge";

const COLORS = {
  matched: "#16a34a",
  related: "#2563eb",
  uncertain: "#d97706",
  missing: "#dc2626",
  unmatchedTrack: "#cbd5e1",
  neutral: "#64748b",
};

const CATEGORY_LABELS = {
  technical_skills: "Technical Skills",
  education: "Education",
  experience: "Experience",
  tools_and_technologies: "Tools",
  other_requirements: "Other Requirements",
};

const EDU_LEVEL_LABELS = {
  1: "Diploma",
  2: "Associate",
  3: "Bachelor's",
  4: "Master's",
  5: "Doctorate",
};

function ChartCard({ title, subtitle, explanation, children, emptyMessage, isEmpty }) {
  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      <div>
        <h3 style={{ margin: 0, fontSize: "15px", fontWeight: 700, color: "#0f172a" }}>{title}</h3>
        {subtitle && (
          <div style={{ fontSize: "12px", color: "#64748b", marginTop: "2px" }}>{subtitle}</div>
        )}
      </div>

      {isEmpty ? (
        <div
          className="card-subtle"
          style={{
            minHeight: "200px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            textAlign: "center",
            color: "#64748b",
            fontSize: "13px",
          }}
        >
          {emptyMessage || "Insufficient data in the uploaded resume or job description for this chart."}
        </div>
      ) : (
        <div style={{ width: "100%", minHeight: "220px" }}>{children}</div>
      )}

      {explanation && (
        <p style={{ margin: 0, fontSize: "12.5px", color: "#475569", lineHeight: 1.5, borderTop: "1px solid #f1f5f9", paddingTop: "8px" }}>
          {explanation}
        </p>
      )}
    </div>
  );
}

export default function VisualAnalyticsPanel({ analysis }) {
  if (!analysis) return null;

  const {
    overall_score = 0,
    score_breakdown,
    skill_category_breakdown = [],
    keyword_analysis = {},
    education_comparison = {},
    experience_comparison = {},
    requirement_matches = [],
  } = analysis;

  // 2. Category-wise Matching (Horizontal Stacked Bar: Matched % vs Unmatched %)
  const components = score_breakdown?.components || {};
  const categoryOrder = [
    "technical_skills",
    "education",
    "experience",
    "tools_and_technologies",
    "other_requirements",
  ];
  const categoryChartData = categoryOrder
    .filter((key) => components[key] != null)
    .map((key) => {
      const matched = Number(Math.max(0, Math.min(100, components[key].score)).toFixed(1));
      const unmatched = Number((100 - matched).toFixed(1));
      return {
        name: CATEGORY_LABELS[key] || key,
        matched,
        unmatched,
      };
    });

  // 3. Matched vs Missing Requirements (Doughnut)
  const reqSummary = keyword_analysis.requirement_status_summary || {};
  const fallbackMatched = requirement_matches.filter((r) =>
    ["Exact match", "Equivalent skill"].includes(r.match_classification)
  ).length;
  const fallbackRelated = requirement_matches.filter((r) => r.match_classification === "Related skill").length;
  const fallbackUncertain = requirement_matches.filter((r) =>
    ["Mentioned but insufficient evidence", "Uncertain"].includes(r.match_classification)
  ).length;
  const fallbackMissing = requirement_matches.filter((r) => r.match_classification === "Missing").length;

  const doughnutData = [
    { name: "Matched", value: reqSummary.matched ?? fallbackMatched, color: COLORS.matched },
    { name: "Related", value: reqSummary.related ?? fallbackRelated, color: COLORS.related },
    {
      name: "Insufficient / Uncertain",
      value: (reqSummary.insufficient_evidence ?? 0) + (reqSummary.uncertain ?? 0) || fallbackUncertain,
      color: COLORS.uncertain,
    },
    { name: "Missing", value: reqSummary.missing ?? fallbackMissing, color: COLORS.missing },
  ].filter((d) => d.value > 0);

  // 4. Required vs Found Skills (Horizontal comparison across categories)
  const reqVsFoundData = skill_category_breakdown
    .filter((c) => (c.jd_skills?.length || 0) > 0 || (c.resume_skills?.length || 0) > 0)
    .map((c) => ({
      name: c.category_label,
      requested: c.jd_skills?.length || 0,
      found: c.matched_skills?.length || 0,
      demonstrated: c.demonstrated_skills?.length ?? c.matched_skills?.length ?? 0,
      totalInResume: c.resume_skills?.length || 0,
    }));

  // 5. Mandatory vs Preferred Requirements (Stacked Bar)
  const mpSummary = keyword_analysis.mandatory_vs_preferred_summary || {};
  const mpChartData = ["mandatory", "preferred", "general"]
    .map((lvl) => {
      const row = mpSummary[lvl] || { fulfilled: 0, partial: 0, unfulfilled: 0 };
      const total = (row.fulfilled || 0) + (row.partial || 0) + (row.unfulfilled || 0);
      return {
        name: lvl.charAt(0).toUpperCase() + lvl.slice(1),
        fulfilled: row.fulfilled || 0,
        partial: row.partial || 0,
        unfulfilled: row.unfulfilled || 0,
        total,
      };
    })
    .filter((d) => d.total > 0);

  // 6. Education Compatibility (Qualification level scale + Specialization indicator)
  const jdEduList = education_comparison.jd_qualifications_structured || [];
  const resEduList = education_comparison.resume_qualifications_structured || [];
  const maxReqLevel = jdEduList.length ? Math.max(...jdEduList.map((q) => q.level_rank || 0)) : 0;
  const maxResLevel = resEduList.length ? Math.max(...resEduList.map((q) => q.level_rank || 0)) : 0;
  const eduLevelChartData =
    maxReqLevel > 0 || maxResLevel > 0
      ? [
          {
            name: "Required by JD",
            levelRank: maxReqLevel,
            label: jdEduList[0]?.display_name || "Not specified",
          },
          {
            name: "Detected in Resume",
            levelRank: maxResLevel,
            label: resEduList[0]?.display_name || "Not detected",
          },
        ]
      : [];

  // 7. Experience Comparison (Required vs Full-time Professional vs Internship vs Projects)
  const expChartData = [
    {
      name: "Required (JD)",
      years: Number(experience_comparison.required_years || 0),
      fill: COLORS.related,
    },
    {
      name: "Professional Work",
      years: Number(experience_comparison.full_time_years ?? experience_comparison.candidate_years ?? 0),
      fill: COLORS.matched,
    },
    {
      name: "Internships",
      years: Number(experience_comparison.internship_years || 0),
      fill: COLORS.uncertain,
    },
    {
      name: "Projects (yrs est.)",
      years: Number(experience_comparison.project_years || 0),
      fill: "#64748b",
    },
  ];
  const hasAnyExpData =
    experience_comparison.required_years != null ||
    experience_comparison.full_time_years != null ||
    experience_comparison.candidate_years != null ||
    experience_comparison.internship_years != null ||
    (experience_comparison.project_count || 0) > 0;

  // 8. Evidence Strength (Matched skills supported by Work, Internships, Projects, Skills-only)
  const evStrength = keyword_analysis.evidence_strength_summary || {};
  const evStrengthData = [
    { name: "Work Experience", count: evStrength.work_experience || 0, fill: COLORS.matched },
    { name: "Internships", count: evStrength.internships || 0, fill: COLORS.related },
    { name: "Projects", count: evStrength.projects || 0, fill: "#0284c7" },
    { name: "Skills Section Only", count: evStrength.skills_section_only || 0, fill: COLORS.uncertain },
  ];
  const totalEvidenceCount = evStrengthData.reduce((acc, d) => acc + d.count, 0);

  return (
    <div className="grid-2">
      {/* 1. Overall Compatibility Score */}
      <ChartCard
        title="1. Overall Estimated Compatibility Score"
        subtitle="Weighted multi-signal compatibility assessment"
        explanation="Combines Technical Skills, Tools & Technologies, Education, Experience, and Other Requirements using configured weights. This is an estimated compatibility score, not an official ATS score."
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "center", minHeight: "220px" }}>
          <ScoreGauge score={overall_score} label="Estimated Match" />
        </div>
      </ChartCard>

      {/* 2. Category-wise Matching */}
      <ChartCard
        title="2. Category-wise Matching"
        subtitle="Matched vs. unmatched percentage across scoring categories"
        isEmpty={categoryChartData.length === 0}
        explanation="Displays the percentage achieved (green) versus remaining gap (gray) in each of the five weighted evaluation categories."
      >
        <div style={{ width: "100%", height: 230 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={categoryChartData}
              layout="vertical"
              margin={{ top: 8, right: 20, left: 16, bottom: 8 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11, fill: "#64748b" }} />
              <YAxis dataKey="name" type="category" width={145} tick={{ fontSize: 12, fill: "#334155" }} />
              <Tooltip formatter={(v, name) => [`${v}%`, name === "matched" ? "Matched" : "Unmatched"]} />
              <Legend />
              <Bar dataKey="matched" name="Matched %" stackId="cat" fill={COLORS.matched} isAnimationActive={false} />
              <Bar dataKey="unmatched" name="Unmatched %" stackId="cat" fill={COLORS.unmatchedTrack} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 3. Matched vs Missing Requirements (Doughnut) */}
      <ChartCard
        title="3. Matched vs. Missing Requirements"
        subtitle={`Classification across ${requirement_matches.length} evaluated JD requirements`}
        isEmpty={doughnutData.length === 0}
        emptyMessage="No distinct sentence-level requirements were parsed from this job description."
        explanation="Separates fully matched (Exact/Equivalent) requirements from Related technologies, Insufficient-evidence/Uncertain items, and requirements not found in the uploaded resume."
      >
        <div style={{ width: "100%", height: 235 }}>
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={doughnutData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="48%"
                innerRadius={52}
                outerRadius={82}
                paddingAngle={2}
                isAnimationActive={false}
              >
                {doughnutData.map((entry) => (
                  <Cell key={entry.name} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(val, name) => [`${val} requirement(s)`, name]} />
              <Legend verticalAlign="bottom" height={32} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 4. Required vs Found Skills */}
      <ChartCard
        title="4. Required vs. Found Skills by Domain"
        subtitle="JD requested skills compared with matching resume skills"
        isEmpty={reqVsFoundData.length === 0}
        emptyMessage="No categorized technical or soft skills were detected for comparison."
        explanation="Compares the number of skills requested in the JD per domain against the skills detected in your resume."
      >
        <div style={{ width: "100%", height: 245 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={reqVsFoundData}
              layout="vertical"
              margin={{ top: 8, right: 20, left: 20, bottom: 8 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} />
              <YAxis dataKey="name" type="category" width={155} tick={{ fontSize: 11, fill: "#334155" }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="requested" name="Requested in JD" fill={COLORS.related} radius={[0, 4, 4, 0]} isAnimationActive={false} />
              <Bar dataKey="found" name="Found in Resume" fill={COLORS.matched} radius={[0, 4, 4, 0]} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 5. Mandatory vs Preferred Requirements */}
      <ChartCard
        title="5. Mandatory vs. Preferred Requirements"
        subtitle="Fulfilled, partial/verification-needed, and unfulfilled counts"
        isEmpty={mpChartData.length === 0}
        emptyMessage="No mandatory or preferred requirement items detected."
        explanation="Mandatory requirements carry 2x weight in scoring. Fulfilled counts Exact and Equivalent matches; Partial includes Related and Insufficient-evidence mentions."
      >
        <div style={{ width: "100%", height: 235 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={mpChartData} margin={{ top: 10, right: 20, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 12, fill: "#334155" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="fulfilled" name="Fulfilled" stackId="mp" fill={COLORS.matched} isAnimationActive={false} />
              <Bar dataKey="partial" name="Partial / Verify" stackId="mp" fill={COLORS.uncertain} isAnimationActive={false} />
              <Bar dataKey="unfulfilled" name="Unfulfilled" stackId="mp" fill={COLORS.missing} isAnimationActive={false} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 6. Education Compatibility */}
      <ChartCard
        title="6. Education Compatibility (Level vs. Specialization)"
        subtitle="Structured comparison of degree level and academic discipline"
        isEmpty={eduLevelChartData.length === 0}
        emptyMessage="Neither the JD nor the resume specified a structured academic qualification."
        explanation={
          education_comparison.summary ||
          "Evaluates qualification level (e.g., Diploma < Bachelor's < Master's) separately from academic specialization (e.g., BCA vs Computer Science)."
        }
      >
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          <div style={{ width: "100%", height: 150 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={eduLevelChartData}
                layout="vertical"
                margin={{ top: 5, right: 20, left: 20, bottom: 5 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  type="number"
                  domain={[0, 5]}
                  ticks={[1, 2, 3, 4, 5]}
                  tickFormatter={(v) => EDU_LEVEL_LABELS[v] || v}
                  tick={{ fontSize: 10, fill: "#64748b" }}
                />
                <YAxis dataKey="name" type="category" width={120} tick={{ fontSize: 12, fill: "#334155" }} />
                <Tooltip
                  formatter={(v, _n, item) => [
                    `${EDU_LEVEL_LABELS[v] || "None"} (${item?.payload?.label || ""})`,
                    "Qualification Level",
                  ]}
                />
                <Bar dataKey="levelRank" radius={[0, 6, 6, 0]} isAnimationActive={false}>
                  {eduLevelChartData.map((entry, idx) => (
                    <Cell key={entry.name} fill={idx === 0 ? COLORS.related : COLORS.matched} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="grid-2" style={{ gap: "10px" }}>
            <div className="card-subtle" style={{ padding: "10px 12px" }}>
              <div style={{ fontSize: "11px", color: "#64748b", fontWeight: 600 }}>QUALIFICATION LEVEL</div>
              <div style={{ fontSize: "12.5px", fontWeight: 600, color: "#0f172a", marginTop: "3px" }}>
                {education_comparison.qualification_level_compatibility || "Not evaluated"}
              </div>
            </div>
            <div className="card-subtle" style={{ padding: "10px 12px" }}>
              <div style={{ fontSize: "11px", color: "#64748b", fontWeight: 600 }}>SPECIALIZATION / DISCIPLINE</div>
              <div style={{ fontSize: "12.5px", fontWeight: 600, color: "#0f172a", marginTop: "3px" }}>
                {education_comparison.specialization_compatibility || "Not evaluated"}
              </div>
            </div>
          </div>
        </div>
      </ChartCard>

      {/* 7. Experience Comparison */}
      <ChartCard
        title="7. Experience Comparison (Work vs. Internships vs. Projects)"
        subtitle={`Projects detected separately: ${experience_comparison.project_count || 0} project(s)`}
        isEmpty={!hasAnyExpData}
        emptyMessage="No required or detected experience durations were found."
        explanation="Compares JD required years against full-time professional work experience. Internships and academic/personal projects are tracked separately and projects are never counted as professional work years."
      >
        <div style={{ width: "100%", height: 235 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={expChartData} margin={{ top: 10, right: 20, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
              <YAxis unit=" yr" tick={{ fontSize: 11, fill: "#64748b" }} />
              <Tooltip formatter={(val) => [`${val} yrs`, "Duration"]} />
              <Bar dataKey="years" radius={[6, 6, 0, 0]} isAnimationActive={false}>
                {expChartData.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      {/* 8. Evidence Strength */}
      <ChartCard
        title="8. Evidence Strength Across Matched Skills"
        subtitle="Supporting resume section for matched technical skills & tools"
        isEmpty={totalEvidenceCount === 0}
        emptyMessage="No matched technical skills or tools found to categorize by evidence strength."
        explanation="Shows how many matched skills are demonstrated in full-time Work Experience, Internships, or Projects versus mentioned only in the Skills section (which receives lower weighting)."
      >
        <div style={{ width: "100%", height: 235 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={evStrengthData} margin={{ top: 10, right: 20, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#64748b" }} />
              <Tooltip formatter={(val) => [`${val} skill(s)`, "Supported Skills"]} />
              <Bar dataKey="count" radius={[6, 6, 0, 0]} isAnimationActive={false}>
                {evStrengthData.map((entry) => (
                  <Cell key={entry.name} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>
    </div>
  );
}
