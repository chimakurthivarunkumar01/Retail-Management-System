import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { forgotPasswordApi, resetPasswordApi } from '../services/authService';

export const ResetPasswordPage: React.FC = () => {
  const [step, setStep] = useState<'request' | 'confirm'>('request');
  const [email, setEmail] = useState('');
  const [resetToken, setResetToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);
    try {
      const res = await forgotPasswordApi(email);
      setStatusMessage(res.message);
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token);
      }
      setStep('confirm');
    } catch (err: any) {
      setErrorMessage(err?.response?.data?.error?.message || 'Unable to process reset request.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage(null);
    setSubmitting(true);
    try {
      const res = await resetPasswordApi(resetToken, newPassword);
      setStatusMessage(res.message);
    } catch (err: any) {
      setErrorMessage(err?.response?.data?.error?.message || 'Unable to reset password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-night text-mist-text flex flex-col justify-center items-center px-6 py-12">
      <div className="w-full max-w-md rounded-card bg-night-panel border border-white/[0.06] p-8">
        <h1 className="text-2xl font-medium">Reset your password</h1>
        {statusMessage && (
          <div className="mt-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200">
            {statusMessage}
          </div>
        )}
        {errorMessage && (
          <div role="alert" className="mt-4 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            {errorMessage}
          </div>
        )}

        {step === 'request' ? (
          <form onSubmit={handleRequest} className="mt-6 space-y-4">
            <div>
              <label htmlFor="reset-email" className="block text-sm font-medium text-mist-text/85">
                Account email
              </label>
              <input
                id="reset-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover text-[15px] font-medium text-white transition-colors"
            >
              {submitting ? 'Sending…' : 'Send Reset Token'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleConfirm} className="mt-6 space-y-4">
            <div>
              <label htmlFor="reset-token" className="block text-sm font-medium text-mist-text/85">
                Reset token
              </label>
              <input
                id="reset-token"
                type="text"
                required
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="new-password" className="block text-sm font-medium text-mist-text/85">
                New password
              </label>
              <input
                id="new-password"
                type="password"
                required
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover text-[15px] font-medium text-white transition-colors"
            >
              {submitting ? 'Updating…' : 'Update Password'}
            </button>
          </form>
        )}

        <p className="mt-6 text-center text-sm text-mist-text/70">
          <Link to="/login" className="text-periwinkle hover:underline">
            Back to sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
