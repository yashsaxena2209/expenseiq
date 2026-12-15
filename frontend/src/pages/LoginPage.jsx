import { useState } from 'react';
import { Link } from 'react-router';

import Alert from '../components/Alert.jsx';
import AuthLayout from '../components/AuthLayout.jsx';
import Button from '../components/Button.jsx';
import TextField from '../components/TextField.jsx';
import { useAuth } from '../hooks/useAuth.jsx';
import { compactErrors, validateEmail } from '../utils/validation.js';

export default function LoginPage() {
  const { login } = useAuth();
  const [form, setForm] = useState({ email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  function update(field) {
    return (event) => {
      setForm((current) => ({ ...current, [field]: event.target.value }));
      setErrors((current) => ({ ...current, [field]: '' }));
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const found = compactErrors({
      email: validateEmail(form.email),
      password: form.password ? '' : 'Enter your password.',
    });
    setErrors(found);
    setFormError('');
    if (Object.keys(found).length) return;

    setSubmitting(true);
    try {
      // On success the PublicOnly route guard redirects to the requested page (or the dashboard).
      await login({ email: form.email.trim(), password: form.password });
    } catch (error) {
      setFormError(
        error.status === 401 ? 'Incorrect email or password.' : error.message,
      );
      setForm((current) => ({ ...current, password: '' }));
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Sign in"
      subtitle="Welcome back. Sign in to see your expenses."
      footer={
        <>
          New to ExpenseIQ?{' '}
          <Link to="/register" className="font-semibold text-emerald-300 hover:text-emerald-200">
            Create an account
          </Link>
        </>
      }
    >
      <form noValidate onSubmit={handleSubmit} className="space-y-5">
        <Alert>{formError}</Alert>
        <TextField
          label="Email"
          type="email"
          name="email"
          autoComplete="email"
          inputMode="email"
          autoFocus
          value={form.email}
          onChange={update('email')}
          error={errors.email}
        />
        <TextField
          label="Password"
          type="password"
          name="password"
          autoComplete="current-password"
          value={form.password}
          onChange={update('password')}
          error={errors.password}
        />
        <Button type="submit" className="w-full" loading={submitting} loadingText="Signing in…">
          Sign in
        </Button>
      </form>
    </AuthLayout>
  );
}
