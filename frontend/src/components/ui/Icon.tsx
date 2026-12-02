const PATHS = {
  search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>,
  upload: <path d="M12 16V4M7 9l5-5 5 5M4 20h16" />,
  close: <path d="M6 6l12 12M18 6 6 18" />,
  back: <path d="M15 6l-6 6 6 6" />,
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  refresh: <path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7" />,
  check: <path d="M5 12.5l4.5 4.5L19 7" />,
  shuffle: <path d="M16 4h4v4M4 20 20 4M20 16v4h-4M4 4l5 5" />,
  menu: <path d="M4 6h16M4 12h16M4 18h16" />,
  overview: <><rect x="3" y="3" width="8" height="8" rx="1" /><rect x="13" y="3" width="8" height="5" rx="1" /><rect x="13" y="10" width="8" height="11" rx="1" /><rect x="3" y="13" width="8" height="8" rx="1" /></>,
  chat: <><path d="M20 11.5a7.5 7.5 0 0 1-7.5 7.5H6l-3 2v-9.5A7.5 7.5 0 0 1 10.5 4H12" /><path d="M16 3h5v5M21 3l-7 7" /></>,
  sources: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5z" /><path d="M4 5.5v15M8 7h8M8 11h8" /></>,
  settings: <><circle cx="12" cy="12" r="3" /><path d="M19.4 15a8 8 0 0 0 0-6l1.2-1-1.5-2.6-1.5.6a8 8 0 0 0-2.6-1.5L14.7 3h-3.1l-.3 1.5a8 8 0 0 0-2.6 1.5l-1.5-.6-1.5 2.6 1.2 1a8 8 0 0 0 0 6l-1.2 1 1.5 2.6 1.5-.6a8 8 0 0 0 2.6 1.5l.3 1.5h3.1l.3-1.5a8 8 0 0 0 2.6-1.5l1.5.6 1.5-2.6z" /></>,
  index: <><path d="M4 19V5M4 19h16" /><path d="m7 15 3-4 3 2 5-7" /></>,
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 16 }: { name: IconName; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[name]}
    </svg>
  );
}

export function Logo({ size = 22 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <rect x="3" y="3" width="14" height="14" rx="3" fill="none" stroke="currentColor" strokeWidth="2" />
      <rect x="9" y="9" width="12" height="12" rx="3" fill="currentColor" />
    </svg>
  );
}
