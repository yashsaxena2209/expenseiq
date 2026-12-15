export default function Spinner({ className = 'h-5 w-5', label = 'Loading' }) {
  return (
    <span role={label ? 'status' : undefined} className="inline-flex items-center">
      <svg className={`animate-spin text-current ${className}`} viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="10" stroke="currentColor" strokeOpacity="0.25" strokeWidth="4" />
        <path d="M22 12a10 10 0 0 0-10-10" stroke="currentColor" strokeWidth="4" strokeLinecap="round" />
      </svg>
      {label && <span className="sr-only">{label}</span>}
    </span>
  );
}

export function FullPageLoader({ label = 'Loading ExpenseIQ' }) {
  return (
    <div className="flex min-h-dvh items-center justify-center bg-slate-950 text-emerald-400">
      <Spinner className="h-8 w-8" label={label} />
    </div>
  );
}
