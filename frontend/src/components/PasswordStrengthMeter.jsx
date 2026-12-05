import React from "react";
import { Check, X } from "lucide-react";

export function evaluatePasswordRules(password = "") {
  return [
    { key: "len", label: "Minimum 6 characters (required)", required: true, met: password.length >= 6 },
    { key: "upper", label: "Uppercase letter (recommended)", required: false, met: /[A-Z]/.test(password) },
    { key: "num", label: "Number (recommended)", required: false, met: /\d/.test(password) },
    { key: "spec", label: "Special character (recommended)", required: false, met: /[^A-Za-z0-9]/.test(password) },
  ];
}

export default function PasswordStrengthMeter({ password }) {
  if (!password) return null;

  const rules = evaluatePasswordRules(password);
  const meetsMinLength = password.length >= 6;
  const bonusScore = rules.filter((r) => !r.required && r.met).length;
  const meterLevel = !meetsMinLength ? 1 : 1 + bonusScore; // 1..4

  let barColor = "bg-rose-500";
  let label = "Too short";
  let labelClass = "text-rose-600";

  if (meetsMinLength && bonusScore >= 3) {
    barColor = "bg-emerald-500";
    label = "Strong";
    labelClass = "text-emerald-600";
  } else if (meetsMinLength && bonusScore >= 1) {
    barColor = "bg-blue-500";
    label = "Good";
    labelClass = "text-blue-600";
  } else if (meetsMinLength) {
    barColor = "bg-amber-500";
    label = "Fair (Meets minimum)";
    labelClass = "text-amber-600";
  }

  return (
    <div className="mt-2 rounded-xl border border-slate-200 bg-slate-50/80 p-3">
      <div className="mb-1.5 flex items-center justify-between text-xs">
        <span className="font-medium text-slate-600">Password Strength</span>
        <span className={`font-semibold ${labelClass}`}>{label}</span>
      </div>
      <div className="mb-2.5 grid grid-cols-4 gap-1.5">
        {[1, 2, 3, 4].map((step) => (
          <div
            key={step}
            className={`h-1.5 rounded-full transition-colors ${
              step <= meterLevel ? barColor : "bg-slate-200"
            }`}
          />
        ))}
      </div>
      <div className="grid grid-cols-1 gap-1 sm:grid-cols-2">
        {rules.map((rule) => (
          <div
            key={rule.key}
            className={`flex items-center gap-1.5 text-xs ${
              rule.met ? "text-emerald-700" : rule.required ? "text-rose-600 font-medium" : "text-slate-500"
            }`}
          >
            {rule.met ? <Check size={13} strokeWidth={2} /> : <X size={13} strokeWidth={2} />}
            <span>{rule.label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
