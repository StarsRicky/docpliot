import Markdown from "react-markdown"
import gfm from "remark-gfm"
import {
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  CircleDashed,
  Copy,
  Check,
  FileText,
  LoaderCircle,
} from "lucide-react"
import { useState } from "react"
import type { Message, Tool } from "./api"

const labels: Record<string, string> = {
  search_knowledge_base: "知识库检索",
  read_uploaded_file: "读取文件",
  calculate: "数学计算",
  format_text: "文本整理",
}
const state = {
  waiting: "等待中",
  running: "执行中",
  success: "成功",
  failed: "失败",
}
const icons = {
  waiting: CircleDashed,
  running: LoaderCircle,
  success: CheckCircle2,
  failed: AlertCircle,
}

function Event({ event: e }: { event: Tool }) {
  const Icon = icons[e.status]
  const args = Object.entries(JSON.parse(e.arguments_json))
    .map(([k, v]) => k + " = " + v)
    .join(" · ")
  return (
    <details className={"event " + e.status}>
      <summary>
        <Icon
          size={17}
          className={e.status === "running" ? "animate-spin" : ""}
        />
        <b>
          {Object.hasOwn(labels, e.tool_name)
            ? labels[e.tool_name]
            : e.tool_name}
        </b>
        <small>{state[e.status]}</small>
        {e.duration_ms != null && (
          <small className="ml-auto">{e.duration_ms} ms</small>
        )}
        <ChevronRight size={16} />
      </summary>
      <section>
        <code>{e.tool_name}</code>
        <p>参数 · {args || "无"}</p>
        <p>结果 · {e.error_message || e.result_summary || "等待返回…"}</p>
      </section>
    </details>
  )
}
export function Bubble({
  message: m,
  events,
}: {
  message: Message
  events: Tool[]
}) {
  const [copied, setCopied] = useState("")
  if (m.role === "user") return <div className="question">{m.content}</div>
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(m.content)
      setCopied("已复制")
    } catch {
      setCopied("请手动复制")
    }
    setTimeout(() => setCopied(""), 1800)
  }
  return (
    <article>
      <div className="flex items-center gap-2 font-bold">
        <img width="28" src="/book.svg" alt="" />
        纸间向导
        {m.status === "running" && (
          <span className="flex gap-2 items-center text-sm muted" role="status">
            <LoaderCircle size={16} className="animate-spin" />
            {events.some((e) => e.status === "running")
              ? "正在调用工具…"
              : events.length
                ? "正在整理结果…"
                : "正在分析问题…"}
          </span>
        )}
      </div>
      <div className="response">
        {events.length > 0 && (
          <div className="timeline">
            {events.map((e) => (
              <Event key={e.id} event={e} />
            ))}
          </div>
        )}
        {m.status === "error" ? (
          <div role="alert">{m.content}</div>
        ) : (
          <div className="markdown">
            <Markdown
              remarkPlugins={[gfm]}
              skipHtml
              components={{
                img: () => null,
                a: ({ children }) => <span>{children}</span>,
              }}
            >
              {m.content}
            </Markdown>
          </div>
        )}
        {m.citations.length > 0 && (
          <section className="mt-4">
            <strong>引用来源</strong>
            {m.citations.map((s) => (
              <details key={s.index} className="source">
                <summary>
                  <FileText size={16} />[{s.index}] {s.document_name}{" "}
                  {s.page_number
                    ? "第 " + s.page_number + " 页"
                    : s.paragraph_number
                      ? "第 " + s.paragraph_number + " 段"
                      : ""}{" "}
                  {s.section}
                  <ChevronRight size={16} />
                </summary>
                <p>{s.excerpt}</p>
                <small>相似度 {s.score.toFixed(3)}</small>
              </details>
            ))}
          </section>
        )}
        {m.status === "done" && (
          <button
            className="flat text-sm mt-2"
            onClick={copy}
            aria-label="复制回答"
          >
            {copied ? <Check size={15} /> : <Copy size={15} />}
            {copied || "复制"}
          </button>
        )}
      </div>
    </article>
  )
}
