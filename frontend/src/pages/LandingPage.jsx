import BrandMark from '../components/BrandMark.jsx';

export default function LandingPage() {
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
          A clearer picture of your spending, coming soon.
        </p>

        <div className="mx-auto mt-10 max-w-md rounded-2xl border border-white/10 bg-white/5 p-5 text-left shadow-2xl shadow-emerald-950/40 backdrop-blur-sm">
          <div className="flex items-start gap-3">
            <span className="relative mt-1.5 flex h-2.5 w-2.5 shrink-0" aria-hidden="true">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-emerald-400" />
            </span>
            <div>
              <p className="text-sm font-semibold text-white">Currently under development</p>
              <p className="mt-1 text-sm leading-6 text-slate-400">
                We are building the first version of ExpenseIQ. Please check back soon.
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
