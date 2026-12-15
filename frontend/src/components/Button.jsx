import Spinner from './Spinner.jsx';

const VARIANTS = {
  primary:
    'bg-emerald-500 text-emerald-950 hover:bg-emerald-400 focus-visible:outline-emerald-300 disabled:bg-emerald-500/50',
  secondary:
    'border border-white/15 bg-white/5 text-slate-100 hover:bg-white/10 focus-visible:outline-slate-300 disabled:opacity-60',
  ghost: 'text-slate-300 hover:bg-white/5 hover:text-white focus-visible:outline-slate-300 disabled:opacity-60',
};

export default function Button({
  children,
  variant = 'primary',
  loading = false,
  loadingText,
  className = '',
  disabled,
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition focus-visible:outline-2 focus-visible:outline-offset-2 disabled:cursor-not-allowed ${VARIANTS[variant]} ${className}`}
      {...props}
    >
      {loading && <Spinner className="h-4 w-4" label="" />}
      {loading && loadingText ? loadingText : children}
    </button>
  );
}
