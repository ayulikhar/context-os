export type SourceId = 'chatgpt' | 'claude' | 'gemini';

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface Conversation {
  id: string;
  title: string;
  source: SourceId;
  createdAt: string;
  messageCount: number;
  summary: string;
  tags: string[];
  messages: Message[];
}

export type SourceStatus = 'imported' | 'importing' | 'not_connected' | 'error';

export interface SourceInfo {
  id: SourceId;
  status: SourceStatus;
  conversations: number;
  messages: number;
  lastImport: string | null;
  exportHint: string;
  fileHint: string;
}

export interface SearchResult {
  id: string;
  conversationId: string;
  source: SourceId;
  title: string;
  snippet: string;
  score: number;
  date: string;
  messageIndex: number;
}

export interface ActivityItem {
  id: string;
  kind: 'import' | 'index' | 'search';
  text: string;
  at: string;
}

export interface OverviewData {
  stats: { conversations: number; messages: number; sourcesConnected: number; sourcesTotal: number; memories: number };
  recent: Conversation[];
  distribution: { source: SourceId; count: number }[];
  activity: ActivityItem[];
}

export interface HealthInfo {
  status: 'ok' | 'mock' | 'error';
  detail: string;
}
