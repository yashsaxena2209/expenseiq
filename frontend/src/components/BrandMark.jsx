export default function BrandMark({ className = '' }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      viewBox="0 0 48 48"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect width="48" height="48" rx="14" fill="#10B981" />
      <path
        d="M14 31.5V24M24 31.5V16.5M34 31.5V20.5"
        stroke="#022C22"
        strokeWidth="4"
        strokeLinecap="round"
      />
    </svg>
  );
}
