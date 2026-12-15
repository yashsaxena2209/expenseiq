import { useState } from 'react';
import { Link } from 'react-router';

import Alert from '../components/Alert.jsx';
import AuthLayout from '../components/AuthLayout.jsx';
import Button from '../components/Button.jsx';
import TextField from '../components/TextField.jsx';
import { useAuth } from '../hooks/useAuth.jsx';
import { MIN_PASSWORD_LENGTH, compactErrors, validateEmail, validateNewPassword } from '../utils/validation.js';

const EMPTY = { firstName: '', lastName: '', email: '', password: '', confirmPassword: '' };

// Backend field names -> form field names.
const SERVER_FIELDS = { first_name: 'firstName', last_name: 'lastName', email: 'email', password: 'password' };

export default function RegisterPage() {
  const { register } = useAuth();
  const [form, setForm] = useState(EMPTY);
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
      password: validateNewPassword(form.password),
      confirmPassword:
        form.confirmPassword === form.password ? '' : "Passwords don't match.",
    });
    setErrors(found);
    setFormError('');
    if (Object.keys(found).length) return;

    setSubmitting(true);
    try {
      await register({
        email: form.email.trim(),
        password: form.password,
        firstName: form.firstName.trim(),
        lastName: form.lastName.trim(),
      });
      // On success the PublicOnly route guard redirects to the dashboard.
    } catch (error) {
      const serverErrors = {};
      for (const [field, message] of Object.entries(error.fieldErrors || {})) {
        if (SERVER_FIELDS[field]) serverErrors[SERVER_FIELDS[field]] = message;
      }
      setErrors(serverErrors);
      setFormError(Object.keys(serverErrors).length ? '' : error.message);
      setSubmitting(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Track your spending in rupees and spot unusual expenses."
      footer={
        <>
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-emerald-300 hover:text-emerald-200">
            Sign in
          </Link>
        </>
      }
    >
      <form noValidate onSubmit={handleSubmit} className="space-y-5">
        <Alert>{formError}</Alert>
        <div className="grid gap-5 sm:grid-cols-2">
          <TextField
            label="First name"
            name="firstName"
            autoComplete="given-name"
            optional
            autoFocus
            value={form.firstName}
            onChange={update('firstName')}
            error={errors.firstName}
            maxLength={150}
          />
          <TextField
            label="Last name"
            name="lastName"
            autoComplete="family-name"
            optional
            value={form.lastName}
            onChange={update('lastName')}
            error={errors.lastName}
            maxLength={150}
          />
        </div>
        <TextField
          label="Email"
          type="email"
          name="email"
          autoComplete="email"
          inputMode="email"
          value={form.email}
          onChange={update('email')}
          error={errors.email}
        />
        <TextField
          label="Password"
          type="password"
          name="password"
          autoComplete="new-password"
          hint={`At least ${MIN_PASSWORD_LENGTH} characters. Avoid common passwords and your email.`}
          value={form.password}
          onChange={update('password')}
          error={errors.password}
        />
        <TextField
          label="Confirm password"
          type="password"
          name="confirmPassword"
          autoComplete="new-password"
          value={form.confirmPassword}
          onChange={update('confirmPassword')}
          error={errors.confirmPassword}
        />
        <Button type="submit" className="w-full" loading={submitting} loadingText="Creating account…">
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}
