import { useState } from 'react';
import { useNavigate } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import PageHeader from '../components/PageHeader.jsx';
import TextField from '../components/TextField.jsx';
import { useAuth } from '../hooks/useAuth.jsx';
import { compactErrors, validateEmail, validateNewPassword } from '../utils/validation.js';

const DANGER =
  'border-rose-400/40! text-rose-200! hover:bg-rose-500/10! focus-visible:outline-rose-300!';

function Section({ title, description, tone = 'default', children }) {
  const border = tone === 'danger' ? 'border-rose-400/25' : 'border-white/10';
  return (
    <section className={`rounded-2xl border ${border} bg-white/[0.03] p-5`}>
      <h2 className={`text-base font-semibold ${tone === 'danger' ? 'text-rose-200' : 'text-white'}`}>{title}</h2>
      {description && <p className="mt-1 text-sm text-slate-400">{description}</p>}
      <div className="mt-4">{children}</div>
    </section>
  );
}

/** Small form-state helper: values, field errors, a form-level error, success text and busy flag. */
function useForm(initial) {
  const [values, setValues] = useState(initial);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [success, setSuccess] = useState('');
  const [busy, setBusy] = useState(false);

  const field = (name) => ({
    name,
    value: values[name],
    error: errors[name],
    onChange: (event) => {
      setValues((current) => ({ ...current, [name]: event.target.value }));
      setErrors((current) => ({ ...current, [name]: '' }));
      setSuccess('');
    },
  });

  /** Run `action` after `validate` passes; map server field names onto form fields. */
  async function submit({ validate, action, fieldMap = {}, onSuccess }) {
    const found = compactErrors(validate(values));
    setErrors(found);
    setFormError('');
    setSuccess('');
    if (Object.keys(found).length) return;
    setBusy(true);
    try {
      const message = await action(values);
      setValues(initial);
      setSuccess(message ?? '');
      onSuccess?.();
    } catch (error) {
      const mapped = {};
      for (const [server, local] of Object.entries(fieldMap)) {
        if (error.fieldErrors?.[server]) mapped[local] = error.fieldErrors[server];
      }
      setErrors(mapped);
      setFormError(Object.keys(mapped).length ? '' : error.message);
    } finally {
      setBusy(false);
    }
  }

  return { values, field, submit, formError, success, busy };
}

function EmailSection() {
  const { user, changeEmail } = useAuth();
  const form = useForm({ newEmail: '', currentPassword: '' });

  return (
    <Section title="Email" description={`You sign in with ${user?.email}.`}>
      <form
        noValidate
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          form.submit({
            validate: ({ newEmail, currentPassword }) => ({
              newEmail: validateEmail(newEmail),
              currentPassword: currentPassword ? '' : 'Enter your current password.',
            }),
            action: async ({ newEmail, currentPassword }) => {
              await changeEmail({ newEmail: newEmail.trim(), currentPassword });
              return `Email changed. Sign in with ${newEmail.trim().toLowerCase()} from now on.`;
            },
            fieldMap: { new_email: 'newEmail', current_password: 'currentPassword' },
          });
        }}
      >
        <Alert>{form.formError}</Alert>
        <Alert tone="success">{form.success}</Alert>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="New email" type="email" inputMode="email" autoComplete="email" {...form.field('newEmail')} />
          <TextField label="Current password" type="password" autoComplete="current-password" {...form.field('currentPassword')} />
        </div>
        <Button type="submit" variant="secondary" loading={form.busy} loadingText="Saving…">
          Change email
        </Button>
      </form>
    </Section>
  );
}

function PasswordSection() {
  const { changePassword } = useAuth();
  const form = useForm({ currentPassword: '', newPassword: '', confirmPassword: '' });

  return (
    <Section title="Password" description="Changing it signs you out on every other device.">
      <form
        noValidate
        className="space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          form.submit({
            validate: ({ currentPassword, newPassword, confirmPassword }) => ({
              currentPassword: currentPassword ? '' : 'Enter your current password.',
              newPassword: validateNewPassword(newPassword),
              confirmPassword: confirmPassword === newPassword ? '' : "Passwords don't match.",
            }),
            action: async ({ currentPassword, newPassword }) => {
              await changePassword({ currentPassword, newPassword });
              return 'Password changed. Other devices have been signed out.';
            },
            fieldMap: { current_password: 'currentPassword', new_password: 'newPassword' },
          });
        }}
      >
        <Alert>{form.formError}</Alert>
        <Alert tone="success">{form.success}</Alert>
        <TextField label="Current password" type="password" autoComplete="current-password" {...form.field('currentPassword')} />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField
            label="New password"
            type="password"
            autoComplete="new-password"
            hint="At least 8 characters, not only numbers."
            {...form.field('newPassword')}
          />
          <TextField label="Confirm new password" type="password" autoComplete="new-password" {...form.field('confirmPassword')} />
        </div>
        <Button type="submit" variant="secondary" loading={form.busy} loadingText="Saving…">
          Change password
        </Button>
      </form>
    </Section>
  );
}

function SessionsSection() {
  const { signOutEverywhere } = useAuth();
  const navigate = useNavigate();
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function handleConfirm() {
    setBusy(true);
    setError('');
    try {
      await signOutEverywhere();
      navigate('/login', { replace: true });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <Section
      title="Sign out everywhere"
      description="Ends every session for your account, on all browsers and devices, including this one."
    >
      <Alert>{error}</Alert>
      {confirming ? (
        <div className="mt-1 flex flex-wrap items-center gap-2">
          <p className="mr-2 text-sm text-slate-300">You'll need to sign in again here too.</p>
          <Button variant="secondary" className={DANGER} loading={busy} loadingText="Signing out…" onClick={handleConfirm}>
            Sign out everywhere
          </Button>
          <Button variant="ghost" disabled={busy} onClick={() => setConfirming(false)}>
            Cancel
          </Button>
        </div>
      ) : (
        <Button variant="secondary" onClick={() => setConfirming(true)}>
          Sign out everywhere…
        </Button>
      )}
    </Section>
  );
}

function DeleteSection() {
  const { deleteAccount, endSession } = useAuth();
  const [open, setOpen] = useState(false);
  const form = useForm({ currentPassword: '' });

  return (
    <Section
      title="Delete account"
      tone="danger"
      description="Permanently deletes your account with all its expenses, budgets and custom categories. This can't be undone."
    >
      {open ? (
        <form
          noValidate
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            form.submit({
              validate: ({ currentPassword }) => ({
                currentPassword: currentPassword ? '' : 'Enter your password to confirm.',
              }),
              action: ({ currentPassword }) => deleteAccount({ currentPassword }),
              fieldMap: { current_password: 'currentPassword' },
              onSuccess: () => {
                // Tokens are already revoked on the server. Forget them and reload on the landing page:
                // a full load also drops everything held in memory, and the route guard can't
                // redirect to /login first.
                endSession();
                window.location.replace('/');
              },
            });
          }}
        >
          <Alert>{form.formError}</Alert>
          <TextField
            label="Confirm with your password"
            type="password"
            autoComplete="current-password"
            autoFocus
            className="sm:max-w-sm"
            {...form.field('currentPassword')}
          />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" variant="secondary" className={DANGER} loading={form.busy} loadingText="Deleting…">
              Delete my account permanently
            </Button>
            <Button variant="ghost" disabled={form.busy} onClick={() => setOpen(false)}>
              Cancel
            </Button>
          </div>
        </form>
      ) : (
        <Button variant="secondary" className={DANGER} onClick={() => setOpen(true)}>
          Delete account…
        </Button>
      )}
    </Section>
  );
}

export default function SettingsPage() {
  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader title="Settings" description="Sign-in details and account security." />
      <EmailSection />
      <PasswordSection />
      <SessionsSection />
      <DeleteSection />
    </div>
  );
}
