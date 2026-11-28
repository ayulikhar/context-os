// The only module that talks to the backend (or to mock data).
// Components call `api.*` and never use fetch directly.
//
// Set VITE_USE_MOCK=false to switch to real FastAPI calls. The endpoint paths below
// are proposals; adjust them to match the backend as it is built.
import {
  MOCK_ACTIVITY, MOCK_CONVERSATIONS, MOCK_DISTRIBUTION, MOCK_RESULTS, MOCK_SOURCES, MOCK_STATS,
} from '../data/mock';
import type {
  Conversation, HealthInfo, OverviewData, SearchResult, SourceId, SourceInfo,
} from '../types';

const BASE: string = import.meta.env.VITE_API_URL ?? '/api';
export const USE_MOCK: boolean = import.meta.env.VITE_USE_MOCK !== 'false';
export const API_BASE = BASE;

export class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message);
    this.name = 'ApiError';
  }
}

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError('Could not reach the backend. Is it running on port 8000?');
  }
  if (!res.ok) throw new ApiError(`Request failed: ${res.status} ${res.statusText}`, res.status);
  return res.json() as Promise<T>;
}

async function resolve<T>(mock: () => T, real: () => Promise<T>, delay = 450): Promise<T> {
  if (!USE_MOCK) return real();
  await wait(delay);
  return mock();
}

const tokens = (q: string) => q.toLowerCase().split(/\W+/).filter((w) => w.length > 2);

export const api = {
  getOverview: (): Promise<OverviewData> =>
    resolve(
      () => ({
        stats: MOCK_STATS,
        recent: MOCK_CONVERSATIONS.slice(0, 5),
        distribution: MOCK_DISTRIBUTION,
        activity: MOCK_ACTIVITY,
      }),
      () => http<OverviewData>('/overview'),
    ),

  listConversations: (): Promise<Conversation[]> =>
    resolve(() => MOCK_CONVERSATIONS, () => http<Conversation[]>('/conversations')),

  getConversation: (id: string): Promise<Conversation> =>
    resolve(
      () => {
        const c = MOCK_CONVERSATIONS.find((x) => x.id === id);
        if (!c) throw new ApiError('Conversation not found', 404);
        return c;
      },
      () => http<Conversation>(`/conversations/${encodeURIComponent(id)}`),
      250,
    ),

  // Mock ranking is plain keyword overlap. Real semantic search needs the embedding layer.
  searchMemory: (query: string): Promise<SearchResult[]> =>
    resolve(
      () => {
        const words = tokens(query);
        return MOCK_RESULTS
          .map((r) => {
            const text = `${r.title} ${r.snippet}`.toLowerCase();
            return { r, hits: words.filter((w) => text.includes(w)).length };
          })
          .filter((x) => x.hits > 0)
          .sort((a, b) => b.hits - a.hits || b.r.score - a.r.score)
          .map((x) => x.r);
      },
      () => http<SearchResult[]>(`/search?q=${encodeURIComponent(query)}`),
      600,
    ),

  listSources: (): Promise<SourceInfo[]> =>
    resolve(() => MOCK_SOURCES, () => http<SourceInfo[]>('/sources'), 350),

  importSource: (source: SourceId, file: File): Promise<{ message: string }> =>
    resolve(
      () => ({ message: `Mock import finished for ${file.name}. Nothing was uploaded.` }),
      () => {
        const body = new FormData();
        body.append('file', file);
        return http<{ message: string }>(`/import/${source}`, { method: 'POST', body });
      },
      1400,
    ),

  /** Always hits the real backend, so Settings can test the connection even in mock mode. */
  pingBackend: async (): Promise<HealthInfo> => {
    try {
      const res = await fetch(`${BASE}/health`);
      return res.ok
        ? { status: 'ok', detail: `GET ${BASE}/health returned ${res.status}` }
        : { status: 'error', detail: `GET ${BASE}/health returned ${res.status}. The backend is up but has no /health route yet.` };
    } catch {
      return { status: 'error', detail: 'Connection refused. Start the backend with uvicorn on port 8000.' };
    }
  },
};
