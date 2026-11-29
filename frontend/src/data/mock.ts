// Mock data only. Nothing in components imports this directly except via services/api.ts
// (and SUGGESTED_QUERIES, which is static UI copy).
import type { ActivityItem, Conversation, SearchResult, SourceInfo } from '../types';

const ago = (hours: number) => new Date(Date.now() - hours * 3_600_000).toISOString();

const msgs = (id: string, hoursAgo: number, pairs: [string, string][]) =>
  pairs.flatMap(([u, a], i) => [
    { id: `${id}-u${i}`, role: 'user' as const, content: u, timestamp: ago(hoursAgo - i * 0.1) },
    { id: `${id}-a${i}`, role: 'assistant' as const, content: a, timestamp: ago(hoursAgo - i * 0.1 - 0.02) },
  ]);

export const MOCK_CONVERSATIONS: Conversation[] = [
  {
    id: 'c1', title: 'Designing the pgvector schema for message embeddings', source: 'chatgpt',
    createdAt: ago(2), messageCount: 24, tags: ['postgres', 'pgvector'],
    summary: 'Table layout for messages, chunks and embeddings; HNSW vs IVFFlat index trade-offs.',
    messages: msgs('c1', 2, [
      ['I want to store embeddings for every message chunk in Postgres. How should I lay out the tables?',
       'Keep messages and chunks separate. A `chunks` table references `message_id`, stores the chunk text, and has a `vector(1536)` column. That lets you re-chunk without touching the raw message rows.'],
      ['HNSW or IVFFlat for the pgvector index?',
       'For a personal corpus under a few million rows, HNSW gives better recall with no training step. IVFFlat builds faster but needs a representative sample before you create the index.'],
    ]),
  },
  {
    id: 'c2', title: 'FastAPI vs Flask for the ingestion service', source: 'claude',
    createdAt: ago(26), messageCount: 18, tags: ['fastapi', 'architecture'],
    summary: 'Decision to use FastAPI for typed request models and background import tasks.',
    messages: msgs('c2', 26, [
      ['Should the import endpoints be FastAPI or Flask? I will be validating large JSON exports.',
       'FastAPI. Pydantic models give you validation and clear errors for malformed exports, and BackgroundTasks covers the first version of long-running imports without a queue.'],
      ['How do I stream a large upload instead of loading it all into memory?',
       'Accept an `UploadFile`, read it in chunks, and parse incrementally with a streaming JSON parser. Write parsed conversations to the database in batches.'],
    ]),
  },
  {
    id: 'c3', title: 'Parsing the ChatGPT conversations.json export', source: 'claude',
    createdAt: ago(72), messageCount: 31, tags: ['import', 'parsing'],
    summary: 'The export stores messages as a node graph under `mapping`; walk from current_node to the root.',
    messages: msgs('c3', 72, [
      ['The ChatGPT export has a "mapping" object with parent and children ids. How do I turn that into a linear conversation?',
       'Start at `current_node` and follow `parent` links to the root, then reverse the list. Skip nodes where `message` is null and system messages with empty content.'],
    ]),
  },
  {
    id: 'c4', title: 'Chunking strategy for long conversations', source: 'gemini',
    createdAt: ago(96), messageCount: 14, tags: ['rag', 'chunking'],
    summary: 'Chunk by turn pairs with overlap, keeping code blocks intact.',
    messages: msgs('c4', 96, [
      ['What chunk size works for retrieving from chat history?',
       'Chunk by user/assistant turn pair rather than fixed tokens, cap at about 400 tokens, and never split inside a fenced code block. Add one turn of overlap so follow-up questions keep their context.'],
    ]),
  },
  {
    id: 'c5', title: 'MCP server tool design for memory lookup', source: 'claude',
    createdAt: ago(144), messageCount: 22, tags: ['mcp', 'design'],
    summary: 'Expose search_memory and get_conversation as the first two tools.',
    messages: msgs('c5', 144, [
      ['What tools should the ContextOS MCP server expose?',
       'Start with two: `search_memory(query, source?, limit)` and `get_conversation(id)`. Keep results small and include source references so the client can cite where a memory came from.'],
    ]),
  },
  {
    id: 'c6', title: 'Rate limiting approach for embedding API calls', source: 'chatgpt',
    createdAt: ago(216), messageCount: 12, tags: ['embeddings', 'rate limiting'],
    summary: 'Batch requests and use exponential backoff with jitter on 429 responses.',
    messages: msgs('c6', 216, [
      ['My bulk embedding job keeps hitting 429 errors. What is a sane rate limiting approach?',
       'Batch inputs per request, cap concurrency with a semaphore, and retry on 429 with exponential backoff plus jitter. Persist progress so a failed run resumes instead of restarting.'],
    ]),
  },
  {
    id: 'c7', title: 'Evaluating embedding models for code-heavy chats', source: 'gemini',
    createdAt: ago(288), messageCount: 19, tags: ['embeddings', 'evaluation'],
    summary: 'Build a small labelled query set from your own history and compare recall@5.',
    messages: msgs('c7', 288, [
      ['How do I pick an embedding model for conversations full of code?',
       'Write 30 to 50 real queries from your own history, note the conversation that should answer each, and compare recall@5 across candidate models. Public benchmarks rarely match chat data.'],
    ]),
  },
  {
    id: 'c8', title: 'Windows PowerShell venv activation errors', source: 'chatgpt',
    createdAt: ago(360), messageCount: 9, tags: ['windows', 'python'],
    summary: 'Execution policy blocks Activate.ps1; set RemoteSigned for the current user.',
    messages: msgs('c8', 360, [
      ['Activate.ps1 says running scripts is disabled on this system.',
       'Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again with `.\\.venv\\Scripts\\Activate.ps1`.'],
    ]),
  },
];

export const MOCK_STATS = {
  conversations: 1284, messages: 28640, sourcesConnected: 3, sourcesTotal: 3, memories: 18402,
};

export const MOCK_DISTRIBUTION = [
  { source: 'chatgpt' as const, count: 612 },
  { source: 'claude' as const, count: 431 },
  { source: 'gemini' as const, count: 241 },
];

export const MOCK_ACTIVITY: ActivityItem[] = [
  { id: 'a1', kind: 'search', text: 'Searched "chunking strategy for long conversations"', at: ago(1) },
  { id: 'a2', kind: 'index', text: 'Indexed 1,204 new memories from Claude', at: ago(5) },
  { id: 'a3', kind: 'import', text: 'Imported 431 conversations from claude-export.zip', at: ago(5.5) },
  { id: 'a4', kind: 'search', text: 'Searched "pgvector index configuration"', at: ago(30) },
  { id: 'a5', kind: 'import', text: 'Imported 241 conversations from Gemini Takeout', at: ago(288) },
  { id: 'a6', kind: 'index', text: 'Re-indexed 612 ChatGPT conversations', at: ago(300) },
];

export const MOCK_SOURCES: SourceInfo[] = [
  {
    id: 'chatgpt', status: 'imported', conversations: 612, messages: 13920, lastImport: ago(120),
    exportHint: 'Settings, Data controls, Export data',
    fileHint: 'conversations.json inside the export .zip',
  },
  {
    id: 'claude', status: 'imported', conversations: 431, messages: 9870, lastImport: ago(5.5),
    exportHint: 'Settings, Privacy, Export data',
    fileHint: 'conversations.json inside the export .zip',
  },
  {
    id: 'gemini', status: 'imported', conversations: 241, messages: 4850, lastImport: ago(288),
    exportHint: 'Google Takeout, select "My Activity" and Gemini Apps',
    fileHint: 'MyActivity.json from the Takeout archive',
  },
];

export const MOCK_RESULTS: SearchResult[] = [
  {
    id: 'r1', conversationId: 'c1', source: 'chatgpt', title: 'Designing the pgvector schema for message embeddings',
    snippet: 'For a personal corpus under a few million rows, HNSW gives better recall with no training step. IVFFlat builds faster but needs a representative sample before you create the index.',
    score: 0.91, date: ago(2), messageIndex: 4,
  },
  {
    id: 'r2', conversationId: 'c4', source: 'gemini', title: 'Chunking strategy for long conversations',
    snippet: 'Chunk by user/assistant turn pair rather than fixed tokens, cap at about 400 tokens, and never split inside a fenced code block.',
    score: 0.88, date: ago(96), messageIndex: 2,
  },
  {
    id: 'r3', conversationId: 'c2', source: 'claude', title: 'FastAPI vs Flask for the ingestion service',
    snippet: 'FastAPI. Pydantic models give you validation and clear errors for malformed exports, and BackgroundTasks covers the first version of long-running imports without a queue.',
    score: 0.86, date: ago(26), messageIndex: 2,
  },
  {
    id: 'r4', conversationId: 'c6', source: 'chatgpt', title: 'Rate limiting approach for embedding API calls',
    snippet: 'Batch inputs per request, cap concurrency with a semaphore, and retry on 429 with exponential backoff plus jitter. Persist progress so a failed run resumes.',
    score: 0.84, date: ago(216), messageIndex: 2,
  },
  {
    id: 'r5', conversationId: 'c5', source: 'claude', title: 'MCP server tool design for memory lookup',
    snippet: 'Start with two tools: search_memory(query, source?, limit) and get_conversation(id). Keep results small and include source references so the client can cite them.',
    score: 0.82, date: ago(144), messageIndex: 2,
  },
  {
    id: 'r6', conversationId: 'c3', source: 'claude', title: 'Parsing the ChatGPT conversations.json export',
    snippet: 'Start at current_node and follow parent links to the root, then reverse the list. Skip nodes where message is null.',
    score: 0.8, date: ago(72), messageIndex: 2,
  },
  {
    id: 'r7', conversationId: 'c7', source: 'gemini', title: 'Evaluating embedding models for code-heavy chats',
    snippet: 'Write 30 to 50 real queries from your own history, note the conversation that should answer each, and compare recall@5 across candidate models.',
    score: 0.78, date: ago(288), messageIndex: 2,
  },
];

export const SUGGESTED_QUERIES = [
  'pgvector index configuration',
  'how did I decide on FastAPI',
  'rate limiting for embedding calls',
  'chunking strategy for chat history',
  'MCP tool design',
];

// Older, lightweight conversations so the "over time" chart and Library look lived-in in mock mode.
const TOPICS = [
  'Refactoring the import pipeline', 'Debugging a flaky Postgres test', 'Naming things in the API',
  'Plan for the weekend hike', 'Summarising a research paper', 'Regex for parsing export dates',
  'Choosing a charting library', 'Draft of a cover letter', 'Understanding async in Python',
  'Meal prep ideas for the week', 'Reviewing a pull request', 'Learning about vector databases',
];
const SRC = ['chatgpt', 'claude', 'gemini'] as const;

export const MOCK_HISTORY: Conversation[] = Array.from({ length: 36 }, (_, i) => {
  const hoursAgo = 24 * 14 + i * 24 * 6 + (i % 5) * 7;
  const title = `${TOPICS[i % TOPICS.length]}`;
  return {
    id: `h${i}`,
    title,
    source: SRC[(i * 7 + 1) % 3],
    createdAt: ago(hoursAgo),
    messageCount: 4 + ((i * 5) % 20),
    tags: [],
    summary: 'A short exchange from your history.',
    messages: msgs(`h${i}`, hoursAgo, [[`Can you help me with: ${title.toLowerCase()}?`, 'Of course. Here is a first pass you can build on.']]),
  };
});

export const MOCK_ALL: Conversation[] = [...MOCK_CONVERSATIONS, ...MOCK_HISTORY];
