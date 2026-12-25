import { useEffect, useRef, useState } from "react"
import { Link, useNavigate, useParams } from "react-router-dom"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import {
  BookOpen,
  ChevronRight,
  Clock3,
  FileText,
  LoaderCircle,
  MessageCircle,
  MessageSquare,
  Moon,
  PanelLeft,
  Paperclip,
  Plus,
  Search,
  Send,
  Settings2,
  Sun,
  Trash2,
  X,
} from "lucide-react"
import { api, type Session, type Detail, type Health } from "./api"
import { Bubble } from "./Conversation"
import Ideas from "./Ideas"

const small = () => window.matchMedia("(max-width: 800px)").matches
const err = (e: unknown) => (e instanceof Error ? e.message : "操作失败")
export default function App() {
  const { id } = useParams()
  const navigate = useNavigate()
  const cache = useQueryClient()
  const [sidebar, setSidebar] = useState(!small())
  const [dark, setDark] = useState(localStorage.theme === "dark")
  const [filter, setFilter] = useState("")
  const [input, setInput] = useState("")
  const [error, setError] = useState("")
  const [posting, setPosting] = useState("")
  const [loading, setLoading] = useState(false)
  const [modal, setModal] = useState<"guide" | "settings" | Session>("guide")
  const dialog = useRef<HTMLDialogElement>(null)
  const search = useRef<HTMLInputElement>(null)
  const file = useRef<HTMLInputElement>(null)
  const editor = useRef<HTMLTextAreaElement>(null)
  const log = useRef<HTMLDivElement>(null)
  const health = useQuery({
    queryKey: ["health"],
    queryFn: () => api<Health>("health"),
  })
  const sessions = useQuery({
    queryKey: ["sessions"],
    queryFn: () => api<Session[]>("sessions"),
  })
  const path = "sessions/" + id
  const chat = useQuery({
    queryKey: ["chat", id],
    enabled: !!id,
    retry: false,
    queryFn: () => api<Detail>(path),
    refetchInterval: (q) =>
      posting || q.state.data?.messages.at(-1)?.status === "running"
        ? 900
        : false,
  })
  const detail = chat.data
  const messages = detail?.messages || []
  const last = messages.at(-1)
  const waiting = last?.status === "running"
  const pending = !!posting && !waiting
  const busy = !!posting || waiting || loading
  const limit = health.data?.max_upload_mb || 5
  const results =
    sessions.data?.filter((s) =>
      s.title.toLowerCase().includes(filter.trim().toLowerCase()),
    ) || []
  const show = (what: typeof modal) => {
    setModal(what)
    dialog.current?.showModal()
  }
  const closeSide = () => {
    if (small()) setSidebar(false)
  }
  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark)
    localStorage.theme = dark ? "dark" : "light"
  }, [dark])
  useEffect(() => {
    const keys = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !dialog.current?.open && small())
        setSidebar(false)
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault()
        setSidebar(true)
        requestAnimationFrame(() => search.current?.focus())
      }
    }
    const resize = () => setSidebar(!small())
    const media = window.matchMedia("(max-width: 800px)")
    media.addEventListener("change", resize)
    window.addEventListener("keydown", keys)
    return () => {
      window.removeEventListener("keydown", keys)
      media.removeEventListener("change", resize)
    }
  }, [])
  useEffect(() => {
    const el = log.current
    if (el) el.scrollTop = el.scrollHeight
  }, [last?.id, last?.status, posting, detail?.tool_calls.length, id])
  useEffect(() => {
    const el = editor.current
    if (el) {
      el.style.height = "auto"
      el.style.height = Math.min(160, el.scrollHeight) + "px"
    }
  }, [input])
  const reset = () => {
    setError("")
    setInput("")
    closeSide()
  }
  const start = () => {
    if (busy) return
    reset()
    setFilter("")
    navigate("/")
    requestAnimationFrame(() => editor.current?.focus())
  }
  const pick = (value: string) => {
    setInput(value)
    setError("")
    editor.current?.focus()
  }
  const refresh = () => cache.invalidateQueries({ queryKey: ["sessions"] })
  async function ensure() {
    if (id) return id
    const s = await api<Session>("sessions", "POST")
    cache.setQueryData(["chat", s.id], {
      ...s,
      files: [],
      messages: [],
      tool_calls: [],
    })
    navigate("/chat/" + s.id)
    void refresh()
    return s.id
  }
  async function submit() {
    const content = input.trim()
    if (!content || busy) return
    setPosting(content)
    setInput("")
    setError("")
    try {
      const sid = await ensure()
      const data = await api<Detail>(
        "sessions/" + sid + "/messages",
        "POST",
        JSON.stringify({ content }),
      )
      await cache.cancelQueries({ queryKey: ["chat", sid] })
      cache.setQueryData(["chat", sid], data)
      void refresh()
    } catch (e) {
      setError(err(e))
      setInput(content)
      void cache.invalidateQueries({ queryKey: ["chat"] })
    } finally {
      setPosting("")
      requestAnimationFrame(() => editor.current?.focus())
    }
  }
  async function upload(item: File) {
    if (busy) return
    if (
      !/\.(md|txt)$/i.test(item.name) ||
      item.size > limit * 1024 * 1024 ||
      !item.size
    ) {
      setError("请上传非空 TXT 或 MD 文件，最大 " + limit + " MB")
      return
    }
    setLoading(true)
    setError("")
    try {
      const sid = await ensure()
      const form = new FormData()
      form.append("file", item)
      await api("sessions/" + sid + "/files", "POST", form)
      await cache.invalidateQueries({ queryKey: ["chat", sid] })
      editor.current?.focus()
    } catch (e) {
      setError(err(e))
    } finally {
      setLoading(false)
    }
  }
  async function remove(target: string, session?: string) {
    setLoading(true)
    setError("")
    try {
      await api(target, "DELETE")
      if (session) {
        cache.removeQueries({ queryKey: ["chat", session] })
        if (id === session) {
          reset()
          navigate("/")
        }
        void refresh()
      } else await chat.refetch()
    } catch (e) {
      setError(err(e))
    } finally {
      setLoading(false)
    }
  }
  const newChat = !messages.length && !posting
  const failure =
    error ||
    sessions.error?.message ||
    health.error?.message ||
    chat.error?.message
  return (
    <div className="shell">
      {sidebar && (
        <>
          <button
            className="scrim"
            aria-label="关闭侧栏"
            onClick={() => setSidebar(false)}
          />
          <aside>
            <div className="brand">
              <img src="/book.svg" alt="" width="41" />
              纸间向导
              <button
                className="icon mobile"
                aria-label="关闭侧栏"
                onClick={() => setSidebar(false)}
              >
                <X />
              </button>
            </div>
            <button disabled={busy} className="create" onClick={start}>
              <Plus size={21} />
              新建对话
            </button>
            <label className="search">
              <Search size={17} />
              <input
                ref={search}
                aria-label="搜索对话"
                placeholder="搜索对话"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
              {filter ? (
                <button aria-label="清除搜索" onClick={() => setFilter("")}>
                  <X size={16} />
                </button>
              ) : (
                <kbd>Ctrl K</kbd>
              )}
            </label>
            <h2 className="history">
              <Clock3 size={17} />
              历史对话
            </h2>
            <nav>
              {results.map((s) => (
                <div
                  key={s.id}
                  className={"entry " + (s.id === id ? "selected" : "")}
                >
                  <button
                    disabled={busy}
                    onClick={() => {
                      reset()
                      navigate("/chat/" + s.id)
                    }}
                    title={s.title}
                  >
                    <MessageSquare size={16} />
                    <span className="truncate">{s.title}</span>
                  </button>
                  <button
                    disabled={busy}
                    onClick={() => show(s)}
                    aria-label={"删除对话 " + s.title}
                  >
                    <Trash2 size={15} />
                  </button>
                </div>
              ))}
              {!results.length && (
                <div className="empty">
                  <MessageCircle size={26} strokeWidth={1.5} />
                  {sessions.isLoading
                    ? "正在加载…"
                    : filter
                      ? "没找到相关对话"
                      : "暂无历史对话"}
                </div>
              )}
            </nav>
            <img className="books" src="/books.svg" alt="" />
            <button className="profile" onClick={() => show("settings")}>
              <span className="avatar">
                <img src="/guide.svg" alt="" />
              </span>
              <span>访客用户</span>
              <Settings2 className="ml-auto" size={19} />
            </button>
          </aside>
        </>
      )}
      <main>
        <header>
          <button
            className="icon"
            aria-label="切换侧栏"
            aria-expanded={sidebar}
            onClick={() => setSidebar(!sidebar)}
          >
            <PanelLeft size={21} />
          </button>
          <span className="divider" />
          <span className="truncate">{detail?.title || "新对话"}</span>
          <button
            className="flat ml-auto shrink-0"
            onClick={() => show("guide")}
          >
            <BookOpen size={18} />
            使用指南
          </button>
          <button
            className="icon"
            aria-label={dark ? "切换浅色" : "切换深色"}
            onClick={() => setDark(!dark)}
          >
            {dark ? <Sun size={20} /> : <Moon size={20} />}
          </button>
        </header>
        {chat.error && !detail ? (
          <div className="m-auto text-center">
            <h1>找不到这段对话</h1>
            <p className="my-4">{err(chat.error)}</p>
            <Link to="/" className="underline">
              返回首页
            </Link>
          </div>
        ) : chat.isLoading ? (
          <LoaderCircle className="animate-spin m-auto" />
        ) : (
          <>
            {!newChat && (
              <div className="log" ref={log}>
                <div className="content" role="log">
                  {messages.map((m) => (
                    <Bubble
                      key={m.id}
                      message={m}
                      events={(detail?.tool_calls || []).filter(
                        (t) => t.message_id === m.id,
                      )}
                    />
                  ))}
                  {pending && (
                    <>
                      <div className="question">{posting}</div>
                      <div className="flex gap-2 items-center" role="status">
                        <LoaderCircle className="animate-spin" size={17} />
                        正在分析问题…
                      </div>
                    </>
                  )}
                </div>
              </div>
            )}
            <div className={newChat ? "welcome" : "dock"}>
              <div className="content">
                {newChat && (
                  <div className="intro">
                    <img className="hero" src="/guide.svg" alt="" />
                    <h1>
                      你好，我是<span>纸间向导</span>！
                    </h1>
                    <p>
                      你的技术文档助手，帮你查资料、读文档、做计算、整理文本。
                    </p>
                  </div>
                )}
                {failure && (
                  <div role="alert">
                    {failure}{" "}
                    <button
                      className="underline"
                      onClick={() => {
                        setError("")
                        void refresh()
                        void health.refetch()
                        if (id) void chat.refetch()
                      }}
                    >
                      {error ? "知道了" : "重试连接"}
                    </button>
                  </div>
                )}
                <form
                  onSubmit={(e) => {
                    e.preventDefault()
                    void submit()
                  }}
                  className="composer"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault()
                    if (e.dataTransfer.files[0])
                      void upload(e.dataTransfer.files[0])
                  }}
                >
                  {detail?.files.map((f) => (
                    <button
                      className="chip"
                      key={f.id}
                      disabled={busy}
                      type="button"
                      aria-label={"移除 " + f.original_name}
                      onClick={() => void remove(path + "/files/" + f.id)}
                    >
                      <FileText size={16} />
                      <span className="truncate">{f.original_name}</span>
                      <X size={14} />
                    </button>
                  ))}
                  <textarea
                    ref={editor}
                    rows={newChat ? 2 : 1}
                    placeholder={
                      busy
                        ? "正在处理，请稍候…"
                        : "输入你的问题，或上传一份文档…"
                    }
                    aria-label="输入你的问题"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    maxLength={4000}
                    onKeyDown={(e) => {
                      if (
                        e.key === "Enter" &&
                        !e.nativeEvent.isComposing &&
                        !e.shiftKey
                      ) {
                        e.preventDefault()
                        void submit()
                      }
                    }}
                  />
                  <div className="flex items-center gap-3">
                    <input
                      type="file"
                      hidden
                      accept=".md,.txt"
                      ref={file}
                      onChange={(e) => {
                        if (e.target.files?.length)
                          void upload(e.target.files[0])
                        e.target.value = ""
                      }}
                    />
                    <button
                      type="button"
                      className="attach"
                      disabled={busy}
                      onClick={() => file.current?.click()}
                    >
                      <Paperclip size={17} />
                      上传文件
                    </button>
                    <small className="muted">TXT / MD · ≤ {limit} MB</small>
                    <button
                      className="send ml-auto"
                      type="submit"
                      disabled={busy || !input.trim()}
                      aria-label="发送问题"
                    >
                      {busy ? (
                        <LoaderCircle className="animate-spin" />
                      ) : (
                        <Send size={21} />
                      )}
                    </button>
                  </div>
                </form>
                {newChat && <Ideas pick={pick} />}
              </div>
            </div>
            <footer>
              {health.data?.mode === "demo"
                ? "本地演示模式 · 仅支持工具体验"
                : "回答由 AI 生成，请核对重要信息"}
            </footer>
          </>
        )}
      </main>
      <dialog
        ref={dialog}
        onClick={(e) => {
          if (e.target === dialog.current) dialog.current.close()
        }}
      >
        <section>
          <button
            className="icon float-right"
            aria-label="关闭"
            onClick={() => dialog.current?.close()}
          >
            <X size={20} />
          </button>
          {modal === "guide" ? (
            <>
              <h2>使用指南</h2>
              <p>
                直接输入问题，按 Enter 发送，Shift + Enter
                换行。点击彩色便签可填入示例。
              </p>
              <p>
                拖入或上传 UTF-8 编码的 TXT、MD 文档，每个文件最多 {limit}{" "}
                MB。文件仅在当前对话中可用，回答时相关内容可能发送至模型服务。
              </p>
              <p>
                展开工具记录可查看执行结果。展开引用来源可核对知宝团子的原文片段。
              </p>
              {health.data?.mode === "demo" && (
                <p>
                  本地演示使用规则选择工具。试试“计算 3 × 380”。完整回答需要配置
                  DeepSeek，知识库检索需要连接知宝团子。
                </p>
              )}
            </>
          ) : modal === "settings" ? (
            <>
              <h2>访客设置</h2>
              <p>
                此浏览器通过匿名 Cookie
                访问历史对话。删除对话将同时删除相关文件和工具记录。
              </p>
              <p>
                当前模式 ·{" "}
                {health.data?.mode === "demo" ? "本地演示" : "DeepSeek"}
              </p>
              <button className="flat" onClick={() => setDark(!dark)}>
                {dark ? "切换浅色" : "切换深色"}
                <ChevronRight size={16} />
              </button>
            </>
          ) : (
            <>
              <h2>删除对话？</h2>
              <p>「{modal.title}」的消息、文件和工具记录将被永久删除。</p>
              <button
                className="danger"
                onClick={() => {
                  dialog.current?.close()
                  void remove("sessions/" + modal.id, modal.id)
                }}
              >
                确认删除
              </button>
            </>
          )}
        </section>
      </dialog>
    </div>
  )
}
