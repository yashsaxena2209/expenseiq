import { Link } from 'react-router';

import BrandMark from '../components/BrandMark.jsx';
import { useAuth } from '../hooks/useAuth.jsx';

export default function LandingPage() {
  const { status } = useAuth();
  return (
    <main className="relative isolate flex min-h-dvh items-center justify-center overflow-hidden bg-slate-950 px-6 py-16 text-slate-100">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute left-1/2 top-0 h-96 w-full max-w-3xl -translate-x-1/2 -translate-y-1/3 rounded-full bg-emerald-500/20 blur-3xl" />
        <div className="absolute bottom-0 right-0 h-72 w-72 translate-x-1/3 translate-y-1/3 rounded-full bg-cyan-500/10 blur-3xl" />
      </div>

      <section className="w-full max-w-2xl text-center" aria-labelledby="landing-title">
        <div className="mx-auto flex h-16 w-16 items-center justify-center">
          <BrandMark className="h-14 w-14 drop-shadow-[0_0_28px_rgba(16,185,129,0.45)]" />
        </div>

        <p className="mt-8 text-xs font-semibold uppercase tracking-[0.22em] text-emerald-300 sm:text-sm sm:tracking-[0.3em]">
          Personal Expense Tracker
        </p>
        <h1
          id="landing-title"
          className="mt-3 text-5xl font-semibold tracking-tight text-white sm:text-6xl"
        >
          ExpenseIQ
        </h1>
        <p className="mx-auto mt-5 max-w-lg text-base leading-7 text-slate-400 sm:text-lg">
          A clearer picture of your spending: track expenses in rupees, see where your money goes and spot unusual transactions.
        </p>

        <div className="mt-10 flex flex-col items-center justify-center gap-3 sm:flex-row">
          {status === 'authenticated' ? (
            <Link
              to="/dashboard"
              className="w-full rounded-xl bg-emerald-500 px-5 py-3 text-sm font-semibold text-emerald-950 hover:bg-emerald-400 sm:w-auto"
            >
              Go to your dashboard
            </Link>
          ) : (
            <>
              <Link
                to="/register"
                className="w-full rounded-xl bg-emerald-500 px-5 py-3 text-sm font-semibold text-emerald-950 hover:bg-emerald-400 sm:w-auto"
              >
                Create an account
              </Link>
              <Link
                to="/login"
                className="w-full rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-slate-100 hover:bg-white/10 sm:w-auto"
              >
                Sign in
              </Link>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
