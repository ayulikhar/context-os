import type { PlatformId, SourceId } from '../types';

export const SOURCE_META: Record<SourceId, { name: string; color: string }> = {
  chatgpt: { name: 'ChatGPT', color: 'var(--src-chatgpt)' },
  claude: { name: 'Claude', color: 'var(--src-claude)' },
  gemini: { name: 'Gemini', color: 'var(--src-gemini)' },
  manual: { name: 'Manual', color: 'var(--src-manual)' },
};

export const SOURCE_IDS: PlatformId[] = ['chatgpt', 'claude', 'gemini'];
