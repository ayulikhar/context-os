// The only module that talks to the backend (or to mock data).
// Components call `api.*` and never use fetch directly.
//
// VITE_USE_MOCK=false  -> real FastAPI calls (paths match the Phase 1 backend)
// VITE_MOCK_EMPTY=true -> mock mode that behaves like an empty database (to preview the first-run welcome)
import {
  MOCK_ACTIVITY, MOCK_ALL, MOCK_DISTRIBUTION, MOCK_RESULTS, MOCK_SOURCES, MOCK_STATS,
} from '../data/mock';
import type {
  Conversation, HealthInfo, OverviewData, PlatformId, SearchResult, SourceId, SourceInfo,
} from '../types';

const BASE: string = import.meta.env.VITE_API_URL ?? '/api';
export const USE_MOCK: boolean = import.meta.env.VITE_USE_MOCK !== 'false';
const MOCK_EMPTY: boolean = import.meta.env.VITE_MOCK_EMPTY === 'true';
export const API_BASE = BASE;

export class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message);
    this.name = 'ApiError';
  }
}

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** Prefer the backend's own explanation ({"message": ...} or {"detail": "..."}) over a generic status line. */
async function errorMessage(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.message === 'string') return body.message;
    if (typeof body?.detail === 'string') return body.detail;
  } catch {
    /* not JSON */
  }
  return `Request failed: ${res.status} ${res.statusText}`;
}

async function httpRaw<T>(path: string, init?: RequestInit): Promise<{ data: T; headers: Headers }> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError('Could not reach the backend. Is it running on port 8000?');
  }
  if (!res.ok) throw new ApiError(await errorMessage(res), res.status);
  return { data: (await res.json()) as T, headers: res.headers };
}

const http = async <T>(path: string, init?: RequestInit): Promise<T> => (await httpRaw<T>(path, init)).data;

async function resolve<T>(mock: () => T, real: () => Promise<T>, delay = 450): Promise<T> {
  if (!USE_MOCK) return real();
  await wait(delay);
  return mock();
}

const tokens = (q: string) => q.toLowerCase().split(/\W+/).filter((w) => w.length > 2);

export interface ConversationPage {
  items: Conversation[];
  total: number;
}

export const api = {
  getOverview: (): Promise<OverviewData> =>
    resolve(
      () =>
        MOCK_EMPTY
          ? {
              stats: { conversations: 0, messages: 0, sourcesConnected: 0, sourcesTotal: 3, memories: 0 },
              recent: [],
              distribution: MOCK_DISTRIBUTION.map((d) => ({ ...d, count: 0 })),
              activity: [],
            }
          : { stats: MOCK_STATS, recent: MOCK_ALL.slice(0, 5), distribution: MOCK_DISTRIBUTION, activity: MOCK_ACTIVITY },
      () => http<OverviewData>('/overview'),
    ),

  /** Newest first. `total` is the number of matching conversations (X-Total-Count from the backend). */
  listConversations: (opts: { limit?: number; offset?: number; source?: SourceId } = {}): Promise<ConversationPage> => {
    const { limit = 50, offset = 0, source } = opts;
    return resolve(
      () => {
        const all = MOCK_EMPTY ? [] : MOCK_ALL.filter((c) => !source || c.source === source);
        return { items: all.slice(offset, offset + limit), total: all.length };
      },
      async () => {
        const qs = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (source) qs.set('source', source);
        const { data, headers } = await httpRaw<Conversation[]>(`/conversations?${qs}`);
        return { items: data, total: Number(headers.get('x-total-count') ?? data.length) };
      },
      350,
    );
  },

  getConversation: (id: string): Promise<Conversation> =>
    resolve(
      () => {
        const c = MOCK_ALL.find((x) => x.id === id);
        if (!c) throw new ApiError('Conversation not found', 404);
        return c;
      },
      () => http<Conversation>(`/conversations/${encodeURIComponent(id)}`),
      250,
    ),

  // Mock ranking is plain keyword overlap. The real backend is keyword search too, until embeddings exist.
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

  importSource: (source: PlatformId, file: File): Promise<{ message: string }> =>
    resolve(
      () => ({ message: `Mock import finished for ${file.name}. Nothing was uploaded.` }),
      () => {
        const body = new FormData();
        body.append('file', file);
        return http<{ message: string }>(`/import/${source}`, { method: 'POST', body });
      },
      1800,
    ),

  /** Always hits the real backend, so Settings can test the connection even in mock mode. */
  pingBackend: async (): Promise<HealthInfo> => {
    try {
      const res = await fetch(`${BASE}/health`);
      return res.ok
        ? { status: 'ok', detail: `GET ${BASE}/health returned ${res.status}` }
        : { status: 'error', detail: `GET ${BASE}/health returned ${res.status}.` };
    } catch {
      return { status: 'error', detail: 'Connection refused. Start the backend with uvicorn on port 8000.' };
    }
  },
};
