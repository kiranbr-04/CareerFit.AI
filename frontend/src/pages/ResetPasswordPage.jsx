import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AlertCircle, CheckCircle2, Loader2, Lock } from "lucide-react";
import AuthLayout from "../layouts/AuthLayout";
import FormInput from "../components/FormInput";
import PasswordStrengthMeter from "../components/PasswordStrengthMeter";
import { confirmPasswordReset } from "../services/api";

export default function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [apiError, setApiError] = useState("");
  const [successMsg, setSuccessMsg] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setApiError("");
    const errors = {};
    if (!token) {
      setApiError("Reset token is missing from the link.");
      return;
    }
    if (newPassword.length < 6) {
      errors.newPassword = "Password must be at least 6 characters long.";
    }
    if (confirmPassword !== newPassword) {
      errors.confirmPassword = "Passwords do not match.";
    }
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setLoading(true);
    try {
      const resp = await confirmPasswordReset({
        token,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setSuccessMsg(resp.message);
    } catch (err) {
      setApiError(err.message || "Password reset failed or link expired.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout>
      <div className="glass-panel rounded-3xl p-5 shadow-glass sm:p-8">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-violet-600 text-white">
            <Lock size={20} strokeWidth={2} />
          </div>
          <h1 className="text-xl font-bold text-slate-900 sm:text-2xl">Set New Password</h1>
          <p className="mt-1 text-sm text-slate-600">
            Create a new password with at least 6 characters.
          </p>
        </div>

        {apiError && (
          <div role="alert" className="mb-4 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700">
            <AlertCircle size={18} strokeWidth={2} className="mt-0.5 shrink-0" />
            <span>{apiError}</span>
          </div>
        )}

        {successMsg ? (
          <div className="space-y-4">
            <div className="flex items-start gap-2.5 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
              <CheckCircle2 size={18} strokeWidth={2} className="mt-0.5 shrink-0 text-emerald-600" />
              <span>{successMsg}</span>
            </div>
            <Link
              to="/login"
              className="inline-flex min-h-[44px] w-full items-center justify-center rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 py-3 text-sm font-semibold text-white no-underline"
            >
              Sign In With New Password
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <div>
              <FormInput
                id="new_password"
                label="New Password"
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="At least 6 characters"
                icon={Lock}
                required
                autoComplete="new-password"
                error={fieldErrors.newPassword}
              />
              <PasswordStrengthMeter password={newPassword} />
            </div>

            <FormInput
              id="confirm_new_password"
              label="Confirm New Password"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              placeholder="Re-enter new password"
              icon={Lock}
              required
              autoComplete="new-password"
              error={fieldErrors.confirmPassword}
            />

            <button
              type="submit"
              disabled={loading}
              className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 py-3 text-sm font-semibold text-white shadow-sm transition hover:brightness-105 disabled:opacity-60"
            >
              {loading && <Loader2 size={16} className="animate-spin" />}
              <span>{loading ? "Updating..." : "Update Password"}</span>
            </button>
          </form>
        )}
      </div>
    </AuthLayout>
  );
}
