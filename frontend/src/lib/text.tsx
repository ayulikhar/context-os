import { Fragment, type ReactNode } from 'react';

/** Wraps occurrences of the query's words in <mark>. */
export function highlight(text: string, query: string): ReactNode {
  const words = query.toLowerCase().split(/\W+/).filter((w) => w.length > 2);
  if (!words.length) return text;
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'gi');
  return text.split(re).map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : <Fragment key={i}>{part}</Fragment>));
}

/** Renders `inline code` spans and highlights query words in the rest. */
export function renderMessage(text: string, query = ''): ReactNode[] {
  return text.split(/(`[^`]+`)/g).map((part, i) =>
    part.length > 2 && part.startsWith('`') && part.endsWith('`') ? (
      <code key={i}>{part.slice(1, -1)}</code>
    ) : (
      <Fragment key={i}>{highlight(part, query)}</Fragment>
    ),
  );
}
