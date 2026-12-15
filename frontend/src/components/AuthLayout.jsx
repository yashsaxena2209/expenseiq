import { Link } from 'react-router';

import BrandMark from './BrandMark.jsx';

export default function AuthLayout({ title, subtitle, children, footer }) {
  return (
    <main className="relative isolate flex min-h-dvh items-center justify-center overflow-hidden bg-slate-950 px-4 py-12 text-slate-100">
      <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10">
        <div className="absolute left-1/2 top-0 h-80 w-full max-w-2xl -translate-x-1/2 -translate-y-1/2 rounded-full bg-emerald-500/15 blur-3xl" />
      </div>
      <div className="w-full max-w-md">
        <Link to="/" className="mx-auto flex w-fit items-center gap-2.5 font-semibold text-white">
          <BrandMark className="h-9 w-9" />
          ExpenseIQ
        </Link>
        <div className="mt-8 rounded-2xl border border-white/10 bg-white/[0.04] p-6 shadow-2xl shadow-emerald-950/30 sm:p-8">
          <h1 className="text-2xl font-semibold tracking-tight text-white">{title}</h1>
          {subtitle && <p className="mt-1.5 text-sm text-slate-400">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </div>
        {footer && <p className="mt-6 text-center text-sm text-slate-400">{footer}</p>}
      </div>
    </main>
  );
}
