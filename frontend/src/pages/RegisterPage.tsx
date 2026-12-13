import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { zodResolver } from '@hookform/resolvers/zod';
import { useAuth } from '../contexts/AuthContext';

const registerSchema = z.object({
  full_name: z.string().min(2, 'Enter your full name'),
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(8, 'Password must be at least 8 characters'),
  shop_name: z.string().min(2, 'Enter your shop name'),
  branch_name: z.string().min(2, 'Enter your main branch name'),
  business_type: z.string().min(2),
});

type RegisterFormValues = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const { registerOwner } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const prefilledEmail = (location.state as { email?: string } | null)?.email || '';
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      email: prefilledEmail,
      branch_name: 'Main Store',
      business_type: 'grocery',
    },
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      await registerOwner(values);
      navigate('/app');
    } catch (err: any) {
      setServerError(err?.response?.data?.error?.message || 'Unable to register store.');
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

      <div className="w-full max-w-lg rounded-card bg-night-panel border border-white/[0.06] p-8">
        <h1 className="text-2xl font-medium">Open your SmartRetail store</h1>
        <p className="mt-2 text-[15px] text-mist-text/75">
          Creates your isolated shop tenant, main branch, and Shop Owner account.
        </p>

        {serverError && (
          <div role="alert" className="mt-5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
            {serverError}
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="mt-6 space-y-4" noValidate>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="full_name" className="block text-sm font-medium text-mist-text/85">
                Owner full name
              </label>
              <input
                id="full_name"
                type="text"
                {...register('full_name')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
                placeholder="Aarav Sharma"
              />
              {errors.full_name && <p className="mt-1 text-xs text-rose-300">{errors.full_name.message}</p>}
            </div>

            <div>
              <label htmlFor="email" className="block text-sm font-medium text-mist-text/85">
                Work email
              </label>
              <input
                id="email"
                type="email"
                {...register('email')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
                placeholder="owner@freshmart.in"
              />
              {errors.email && <p className="mt-1 text-xs text-rose-300">{errors.email.message}</p>}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="shop_name" className="block text-sm font-medium text-mist-text/85">
                Shop / brand name
              </label>
              <input
                id="shop_name"
                type="text"
                {...register('shop_name')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
                placeholder="FreshMart Superstore"
              />
              {errors.shop_name && <p className="mt-1 text-xs text-rose-300">{errors.shop_name.message}</p>}
            </div>

            <div>
              <label htmlFor="branch_name" className="block text-sm font-medium text-mist-text/85">
                Main branch name
              </label>
              <input
                id="branch_name"
                type="text"
                {...register('branch_name')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
              />
              {errors.branch_name && <p className="mt-1 text-xs text-rose-300">{errors.branch_name.message}</p>}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="business_type" className="block text-sm font-medium text-mist-text/85">
                Business type
              </label>
              <select
                id="business_type"
                {...register('business_type')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
              >
                <option value="grocery">Grocery Store</option>
                <option value="supermarket">Supermarket</option>
                <option value="pharmacy_retail">Pharmacy &amp; Retail</option>
                <option value="specialty_food">Specialty Food</option>
              </select>
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-mist-text/85">
                Password
              </label>
              <input
                id="password"
                type="password"
                {...register('password')}
                className="mt-1.5 w-full rounded-xl bg-night-elevated border border-white/10 px-4 py-2.5 text-[15px] text-mist-text focus:border-periwinkle focus:outline-none"
                placeholder="Min. 8 characters"
              />
              {errors.password && <p className="mt-1 text-xs text-rose-300">{errors.password.message}</p>}
            </div>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-2 w-full h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover disabled:opacity-60 text-[15px] font-medium text-white transition-colors"
          >
            {isSubmitting ? 'Creating store…' : 'Create Store Account'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-mist-text/70">
          Already registered?{' '}
          <Link to="/login" className="text-periwinkle hover:underline font-medium">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
};
