import { fmtMonth } from './format';

const SHORT_MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export interface MonthBucket {
  label: string; // "Nov"
  full: string; // "November 2026"
  value: number;
}

/** Counts per calendar month for the last `months` months, oldest first, ending with the current month. */
export function monthlyCounts(dates: string[], months = 8, now: Date = new Date()): MonthBucket[] {
  const keyOf = (d: Date) => `${d.getFullYear()}-${d.getMonth()}`;
  const buckets = new Map<string, MonthBucket>();
  for (let i = months - 1; i >= 0; i--) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1);
    buckets.set(keyOf(d), {
      label: SHORT_MONTHS[d.getMonth()], // fixed 3-letter labels; locale data varies ("Sept")
      full: d.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' }),
      value: 0,
    });
  }
  for (const iso of dates) {
    const b = buckets.get(keyOf(new Date(iso)));
    if (b) b.value += 1;
  }
  return [...buckets.values()];
}

/** Groups an already newest-first list under month headings. */
export function groupByMonth<T extends { createdAt: string }>(items: T[]): { label: string; items: T[] }[] {
  const groups: { label: string; items: T[] }[] = [];
  for (const item of items) {
    const label = fmtMonth(item.createdAt);
    const last = groups[groups.length - 1];
    if (last && last.label === label) last.items.push(item);
    else groups.push({ label, items: [item] });
  }
  return groups;
}
