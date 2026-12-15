export default function EmptyState({ title, children }) {
  return (
    <div className="rounded-2xl border border-dashed border-white/15 bg-white/[0.02] px-6 py-14 text-center">
      <p className="text-base font-semibold text-white">{title}</p>
      {children && <div className="mx-auto mt-2 max-w-md text-sm text-slate-400">{children}</div>}
    </div>
  );
}
