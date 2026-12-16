import { useState } from 'react';
import { Link } from 'react-router';

import Alert from '../components/Alert.jsx';
import Button from '../components/Button.jsx';
import PageHeader from '../components/PageHeader.jsx';
import { Avatar, displayNameOf } from '../components/ProfileMenu.jsx';
import TextField from '../components/TextField.jsx';
import { useAuth } from '../hooks/useAuth.jsx';
import { formatDate } from '../utils/format.js';

const NAME_MAX = 150;

export default function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const [form, setForm] = useState({ firstName: user?.first_name ?? '', lastName: user?.last_name ?? '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);

  const unchanged = form.firstName.trim() === (user?.first_name ?? '') && form.lastName.trim() === (user?.last_name ?? '');

  function update(field) {
    return (event) => {
      setForm((current) => ({ ...current, [field]: event.target.value }));
      setErrors((current) => ({ ...current, [field]: '' }));
      setSaved(false);
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError('');
    setSaved(false);
    setSaving(true);
    try {
      await updateProfile({ firstName: form.firstName.trim(), lastName: form.lastName.trim() });
      setForm((current) => ({ firstName: current.firstName.trim(), lastName: current.lastName.trim() }));
      setSaved(true);
    } catch (error) {
      setErrors({ firstName: error.fieldErrors.first_name, lastName: error.fieldErrors.last_name });
      setFormError(error.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <PageHeader title="Edit profile" description="How your name appears in ExpenseIQ." />

      <section className="flex items-center gap-4 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
        <Avatar user={user} className="h-14 w-14 text-lg" />
        <div className="min-w-0">
          <p className="truncate text-lg font-semibold text-white">{displayNameOf(user)}</p>
          <p className="truncate text-sm text-slate-400">{user?.email}</p>
          {user?.date_joined && <p className="mt-0.5 text-xs text-slate-500">Member since {formatDate(user.date_joined.slice(0, 10))}</p>}
        </div>
      </section>

      <form noValidate onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-white/10 bg-white/[0.03] p-5">
        <Alert>{formError}</Alert>
        {saved && <Alert tone="success">Profile saved.</Alert>}
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="First name"
            name="first_name"
            autoComplete="given-name"
            maxLength={NAME_MAX}
            optional
            value={form.firstName}
            onChange={update('firstName')}
            error={errors.firstName}
          />
          <TextField
            label="Last name"
            name="last_name"
            autoComplete="family-name"
            maxLength={NAME_MAX}
            optional
            value={form.lastName}
            onChange={update('lastName')}
            error={errors.lastName}
          />
        </div>
        <div>
          <p className="text-sm font-medium text-slate-200">Email</p>
          <p className="mt-1.5 text-sm text-slate-300">{user?.email}</p>
          <p className="mt-1 text-xs text-slate-500">
            Your email is how you sign in.{' '}
            <Link to="/settings" className="font-semibold text-emerald-300 hover:text-emerald-200">
              Change it in Settings
            </Link>
          </p>
        </div>
        <Button type="submit" loading={saving} loadingText="Saving…" disabled={unchanged}>
          Save changes
        </Button>
      </form>
    </div>
  );
}
