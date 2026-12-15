// Quick client-side checks for instant feedback. The backend remains the authority
// (it also rejects common, all-numeric and email-like passwords).

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
export const MIN_PASSWORD_LENGTH = 8;

export function validateEmail(value) {
  const email = value.trim();
  if (!email) return 'Enter your email address.';
  if (!EMAIL_PATTERN.test(email)) return 'Enter a valid email address, like name@example.com.';
  return '';
}

export function validateNewPassword(value) {
  if (!value) return 'Choose a password.';
  if (value.length < MIN_PASSWORD_LENGTH) return `Use at least ${MIN_PASSWORD_LENGTH} characters.`;
  if (/^\d+$/.test(value)) return "A password can't be only numbers.";
  return '';
}

/** Drop empty messages so `Object.keys(errors).length` means "has errors". */
export function compactErrors(errors) {
  return Object.fromEntries(Object.entries(errors).filter(([, message]) => message));
}

export const AMOUNT_PATTERN = /^\d{1,10}(\.\d{1,2})?$/;

/** Mirrors the backend: Decimal(12,2), greater than zero, not in the future, description required. */
export function validateExpense({ amount, spentOn, description, category }, today) {
  const errors = {};
  const cleanAmount = amount.trim().replace(/,/g, '');
  if (!cleanAmount) errors.amount = 'Enter the amount.';
  else if (!AMOUNT_PATTERN.test(cleanAmount)) errors.amount = 'Use a number with up to 2 decimal places, like 249.50.';
  else if (Number(cleanAmount) <= 0) errors.amount = 'Amount must be greater than zero.';

  if (!spentOn) errors.spentOn = 'Choose the date.';
  else if (spentOn > today) errors.spentOn = 'Expense date cannot be in the future.';

  if (!description.trim()) errors.description = 'Describe what this was for.';
  else if (description.trim().length > 255) errors.description = 'Keep it under 255 characters.';

  if (!category) errors.category = 'Choose a category.';
  return errors;
}

/** Money input -> '1200.50', or an error message. */
export function validateAmount(value, { label = 'amount' } = {}) {
  const clean = value.trim().replace(/,/g, '');
  if (!clean) return { error: `Enter the ${label}.` };
  if (!AMOUNT_PATTERN.test(clean)) return { error: 'Use a number with up to 2 decimal places.' };
  if (Number(clean) <= 0) return { error: 'Must be greater than zero.' };
  return { value: clean };
}
