import { useEffect, useId, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router';

import Spinner from './Spinner.jsx';

export const PROFILE_LINKS = [
  { to: '/profile', label: 'Edit profile' },
  { to: '/settings', label: 'Settings' },
];

export function displayNameOf(user) {
  const full = [user?.first_name, user?.last_name].filter(Boolean).join(' ');
  return full || user?.email || '';
}

export function initialsOf(user) {
  const parts = [user?.first_name, user?.last_name].filter(Boolean);
  const letters = parts.length ? parts.map((part) => part[0]) : [user?.email?.[0] ?? '?'];
  return letters.join('').slice(0, 2).toUpperCase();
}

export function Avatar({ user, className = 'h-8 w-8 text-xs' }) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex shrink-0 items-center justify-center rounded-full bg-emerald-500/20 font-semibold text-emerald-200 ring-1 ring-emerald-400/30 ${className}`}
    >
      {initialsOf(user)}
    </span>
  );
}

const ITEM =
  'flex w-full items-center rounded-lg px-3 py-2 text-left text-sm text-slate-200 hover:bg-white/5 hover:text-white focus:bg-white/10 focus:text-white focus:outline-none';

/** Account dropdown in the header: name/email, profile and settings links, sign out. */
export default function ProfileMenu({ user, onSignOut, signingOut }) {
  const [open, setOpen] = useState(false);
  const menuId = useId();
  const rootRef = useRef(null);
  const buttonRef = useRef(null);
  const location = useLocation();

  const items = () => [...(rootRef.current?.querySelectorAll('[role="menuitem"]') ?? [])];
  const focusItem = (index) => {
    const list = items();
    if (list.length) list[(index + list.length) % list.length].focus();
  };

  // Close after navigating, and when clicking anywhere outside the menu.
  useEffect(() => setOpen(false), [location.pathname]);
  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (event) => {
      if (!rootRef.current?.contains(event.target)) setOpen(false);
    };
    // Escape closes the menu wherever focus is (after a mouse click it is still on the button).
    const onKeyDown = (event) => {
      if (event.key !== 'Escape') return;
      setOpen(false);
      buttonRef.current?.focus();
    };
    document.addEventListener('pointerdown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('pointerdown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  function openAndFocus(index) {
    setOpen(true);
    requestAnimationFrame(() => focusItem(index));
  }

  function onButtonKeyDown(event) {
    if (event.key === 'ArrowDown' || event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      openAndFocus(0);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      openAndFocus(-1);
    }
  }

  function onMenuKeyDown(event) {
    const list = items();
    const current = list.indexOf(document.activeElement);
    if (event.key === 'ArrowDown') focusItem(current + 1);
    else if (event.key === 'ArrowUp') focusItem(current - 1);
    else if (event.key === 'Home') focusItem(0);
    else if (event.key === 'End') focusItem(-1);
    else if (event.key === 'Tab') {
      setOpen(false);
      return;
    } else return;
    event.preventDefault();
  }

  const name = displayNameOf(user);

  return (
    <div ref={rootRef} className="relative">
      <button
        ref={buttonRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => setOpen((value) => !value)}
        onKeyDown={onButtonKeyDown}
        className="flex items-center gap-2 rounded-xl py-1.5 pl-1.5 pr-2.5 text-sm text-slate-200 hover:bg-white/5 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-300"
      >
        <Avatar user={user} />
        <span className="max-w-40 truncate">{name}</span>
        <span className="sr-only">, account menu</span>
        <svg viewBox="0 0 20 20" className={`h-4 w-4 text-slate-400 transition ${open ? 'rotate-180' : ''}`} fill="currentColor" aria-hidden="true">
          <path d="M5.2 7.7a.75.75 0 0 1 1.06.04L10 11.6l3.74-3.86a.75.75 0 1 1 1.08 1.04l-4.28 4.42a.75.75 0 0 1-1.08 0L5.16 8.78a.75.75 0 0 1 .04-1.06Z" />
        </svg>
      </button>

      {open && (
        <div
          id={menuId}
          role="menu"
          aria-label="Account"
          onKeyDown={onMenuKeyDown}
          className="absolute right-0 top-full z-50 mt-2 w-64 rounded-2xl border border-white/10 bg-slate-900 p-1.5 shadow-xl shadow-black/40"
        >
          <div className="flex items-center gap-3 px-3 py-2.5">
            <Avatar user={user} className="h-9 w-9 text-sm" />
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-white">{name}</p>
              {name !== user?.email && <p className="truncate text-xs text-slate-400">{user?.email}</p>}
            </div>
          </div>
          <div role="separator" className="my-1 h-px bg-white/10" />
          {PROFILE_LINKS.map((link) => (
            <Link key={link.to} to={link.to} role="menuitem" tabIndex={-1} className={ITEM}>
              {link.label}
            </Link>
          ))}
          <div role="separator" className="my-1 h-px bg-white/10" />
          <button
            type="button"
            role="menuitem"
            tabIndex={-1}
            className={`${ITEM} gap-2`}
            onClick={onSignOut}
            disabled={signingOut}
          >
            {signingOut && <Spinner className="h-4 w-4" label="" />}
            {signingOut ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      )}
    </div>
  );
}
