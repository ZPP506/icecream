export type AgentEventType =
  | 'tool_call'
  | 'tool_result'
  | 'assistant_delta'
  | 'done'
  | 'error'

export interface AgentEvent {
  type: AgentEventType
  run_id: string
  name?: string
  input?: Record<string, unknown>
  output?: string
  content?: string
  message?: string
  duration_ms?: number
  timestamp: number
}

export type ToolCallStatus = 'running' | 'done' | 'error'

export interface ToolCallState {
  id: string
  name: string
  input: Record<string, unknown>
  output?: string
  status: ToolCallStatus
}

export type MessageRole = 'user' | 'assistant' | 'error'

export interface Message {
  id: string
  role: MessageRole
  content: string
  toolCalls?: ToolCallState[]
  createdAt: number
}

export interface Session {
  id: string
  title: string
  createdAt: number
}

export interface Skill {
  name: string
  description: string
  version: string
  enabled: boolean
}

export interface StreamingBlock {
  sessionId: string
  deltaText: string
  toolCalls: ToolCallState[]
}
