/** Positioned tooltip inside a `relative` chart container. Content is React nodes (rendered as text). */
export default function ChartTooltip({ tip }) {
  if (!tip) return null;
  return (
    <div
      role="presentation"
      className="pointer-events-none absolute z-10 w-max max-w-56 -translate-x-1/2 -translate-y-full rounded-lg border border-white/10 bg-slate-900/95 px-3 py-2 text-xs text-slate-300 shadow-xl"
      style={{ left: tip.x, top: tip.y - 8 }}
    >
      {tip.content}
    </div>
  );
}
