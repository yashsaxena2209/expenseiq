const TONES = {
  error: 'border-rose-400/30 bg-rose-500/10 text-rose-200',
  info: 'border-sky-400/30 bg-sky-500/10 text-sky-200',
  success: 'border-emerald-400/30 bg-emerald-500/10 text-emerald-200',
};

export default function Alert({ tone = 'error', children }) {
  if (!children) return null;
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={`rounded-xl border px-4 py-3 text-sm ${TONES[tone]}`}>
      {children}
    </div>
  );
}
