import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useAuth } from '../contexts/AuthContext';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login(values);
      navigate('/app');
    } catch (err: any) {
      setServerError(err?.response?.data?.error?.message || 'Unable to sign in. Check your credentials.');
    }
  };

  return (
    <div className="min-h-screen bg-night text-mist-text flex flex-col justify-center items-center px-6 py-12">
      <Link to="/" className="mb-8 flex items-center gap-2.5">
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-full border border-white/25 bg-white/10">
          <span className="h-2.5 w-2.5 rounded-full bg-periwinkle" />
        </span>
        <span className="text-[13px] font-medium uppercase tracking-[0.22em]">SmartRetail</span>
      </Link>

      <div className="w-full max-w-md rounded-card bg-night-panel border border-white/[0.06] p-8">
        <h1 className="text-2xl font-medium">Sign in to your store</h1>
        <p className="mt-2 text-[15px] text-mist-text/75">
          Access your live batch inventory, expiry alerts, and POS billing.
        </p>

        {serverError && (
          <div role="alert" className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-5" noValidate>
          <div>
            <label htmlFor="email" className="block text-sm font-medium text-mist-text/85">
              Work email
            </label>
            <input
              id="email"
              type="email"
              autoComplete="email"
              {...register('email')}
              className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text placeholder:text-mist-text/45 focus:border-periwinkle focus:outline-none"
              placeholder="owner@yourstore.in"
            />
            {errors.email && <p className="mt-1.5 text-xs text-rose-300">{errors.email.message}</p>}
          </div>

          <div>
            <div className="flex items-center justify-between">
              <label htmlFor="password" className="block text-sm font-medium text-mist-text/85">
                Password
              </label>
              <Link to="/reset-password" className="text-xs text-periwinkle hover:underline">
                Forgot password?
              </Link>
            </div>
            <input
              id="password"
              type="password"
              autoComplete="current-password"
              {...register('password')}
              className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text placeholder:text-mist-text/45 focus:border-periwinkle focus:outline-none"
              placeholder="••••••••"
            />
            {errors.password && <p className="mt-1.5 text-xs text-rose-300">{errors.password.message}</p>}
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover disabled:opacity-60 text-[15px] font-medium text-white transition-colors"
          >
            {isSubmitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-mist-text/70">
          New to SmartRetail?{' '}
          <Link to="/register" className="text-periwinkle hover:underline font-medium">
            Open your store
          </Link>
        </p>
      </div>
    </div>
  );
};
