export function Logo({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="8" className="fill-accent" />
      <path
        d="M16 6a4 4 0 0 0-4 4v6a4 4 0 0 0 8 0v-6a4 4 0 0 0-4-4Zm-7 10h2a5 5 0 0 0 10 0h2a7 7 0 0 1-6 6.9V26h-2v-3.1A7 7 0 0 1 9 16Z"
        className="fill-surface"
      />
    </svg>
  );
}
