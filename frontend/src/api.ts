export type Session = { id: string; title: string; updated_at: string }
export type Attachment = {
  id: string
  original_name: string
  file_size: number
}
export type Source = {
  index: number
  document_name: string
  page_number?: number
  paragraph_number?: number
  section?: string
  score: number
  excerpt: string
}
export type Message = {
  id: string
  role: "user" | "assistant"
  content: string
  status: "running" | "error" | "done"
  citations: Source[]
}
export type Tool = {
  id: string
  message_id: string
  tool_name: string
  arguments_json: string
  result_summary: string
  duration_ms: number | null
  error_message?: string
  status: "waiting" | "running" | "success" | "failed"
}
export type Detail = Session & {
  messages: Message[]
  tool_calls: Tool[]
  files: Attachment[]
}
export type Health = { mode: "deepseek" | "demo"; max_upload_mb: number }
export async function api<T>(
  path: string,
  method = "GET",
  body?: FormData | string,
): Promise<T> {
  let response: Response
  try {
    response = await fetch("/api/" + path, {
      method,
      body,
      headers:
        typeof body === "string"
          ? { "Content-Type": "application/json" }
          : undefined,
    })
  } catch {
    throw new Error("无法连接服务器，请检查网络后重试")
  }
  if (response.status === 204) return undefined as T
  const value = await response.json().catch(() => null)
  if (!response.ok || !value)
    throw new Error(
      typeof value?.detail === "string"
        ? value.detail
        : "服务暂不可用，请稍后重试",
    )
  return value
}
