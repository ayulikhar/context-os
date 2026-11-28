import type { SourceId } from '../types';

export const SOURCE_META: Record<SourceId, { name: string; color: string }> = {
  chatgpt: { name: 'ChatGPT', color: 'var(--src-chatgpt)' },
  claude: { name: 'Claude', color: 'var(--src-claude)' },
  gemini: { name: 'Gemini', color: 'var(--src-gemini)' },
};

export const SOURCE_IDS: SourceId[] = ['chatgpt', 'claude', 'gemini'];
