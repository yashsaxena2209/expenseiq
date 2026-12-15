import { useId } from 'react';

const CONTROL =
  'mt-1.5 block w-full rounded-xl border bg-slate-900/80 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:ring-2';
const OK = 'border-white/10 focus:border-emerald-400 focus:ring-emerald-400/30';
const BAD = 'border-rose-400/70 focus:border-rose-400 focus:ring-rose-400/30';

function Field({ label, error, hint, optional, className, children }) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const controlProps = {
    id,
    'aria-invalid': error ? true : undefined,
    'aria-describedby': [hintId, errorId].filter(Boolean).join(' ') || undefined,
    className: `${CONTROL} ${error ? BAD : OK}`,
  };
  return (
    <div className={className}>
      <label htmlFor={id} className="flex items-baseline justify-between text-sm font-medium text-slate-200">
        {label}
        {optional && <span className="text-xs font-normal text-slate-500">Optional</span>}
      </label>
      {children(controlProps)}
      {hint && !error && (
        <p id={hintId} className="mt-1.5 text-xs text-slate-500">
          {hint}
        </p>
      )}
      {error && (
        <p id={errorId} className="mt-1.5 text-xs text-rose-300">
          {error}
        </p>
      )}
    </div>
  );
}

export function SelectField({ label, error, hint, optional, className = '', children, ...props }) {
  return (
    <Field label={label} error={error} hint={hint} optional={optional} className={className}>
      {(control) => (
        <select {...control} {...props}>
          {children}
        </select>
      )}
    </Field>
  );
}

export function TextAreaField({ label, error, hint, optional, className = '', ...props }) {
  return (
    <Field label={label} error={error} hint={hint} optional={optional} className={className}>
      {(control) => <textarea rows={3} {...control} {...props} />}
    </Field>
  );
}
