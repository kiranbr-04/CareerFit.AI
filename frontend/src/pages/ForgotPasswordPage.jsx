import React, { useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, KeyRound, Loader2, Mail } from "lucide-react";
import AuthLayout from "../layouts/AuthLayout";
import FormInput from "../components/FormInput";
import { requestPasswordReset } from "../services/api";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!EMAIL_RE.test(email.trim())) {
      setError("Please enter a valid email address.");
      return;
    }
    setLoading(true);
    try {
      const resp = await requestPasswordReset(email.trim());
      setResult(resp);
    } catch (err) {
      setError(err.message || "Unable to send password reset request.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <div className="glass-panel rounded-3xl p-6 shadow-glass sm:p-8">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 text-white">
            <KeyRound size={20} />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Forgot Password</h1>
          <p className="mt-1 text-sm text-slate-600">
            Enter your registered email to receive an expiring reset link.
          </p>
        </div>

        {error && (
          <div role="alert" className="mb-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700">
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {result ? (
          <div className="space-y-4">
            <div className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
              <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-emerald-600" />
              <span>{result.message}</span>
            </div>

            {result.dev_preview_token && (
              <div className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-900">
                <p className="font-semibold">Development Reset Link Preview</p>
                <Link
                  to={`/reset-password?token=${encodeURIComponent(result.dev_preview_token)}`}
                  className="mt-2 inline-flex rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white no-underline"
                >
                  Open Password Reset Page
                </Link>
              </div>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <FormInput
              id="forgot_email"
              label="Email Address"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="jordan@example.com"
              icon={Mail}
              required
              autoComplete="email"
            />
            <button
              type="submit"
              disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 py-3 text-sm font-semibold text-white shadow-sm transition hover:brightness-105 disabled:opacity-60"
            >
              {loading && <Loader2 size={16} className="animate-spin" />}
              <span>{loading ? "Sending..." : "Send Reset Link"}</span>
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-slate-600">
          Remembered your password?{" "}
          <Link to="/login" className="font-semibold text-blue-600 hover:underline">
            Back to Sign In
          </Link>
        </p>
      </div>
    </AuthLayout>
  );
}
