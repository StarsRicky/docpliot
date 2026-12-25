import { ArrowUpRight, Lightbulb, RefreshCw } from "lucide-react"
import { useState } from "react"

const ideas = [
  [
    "知识库检索",
    "出差住宿费的报销标准是什么？",
    "年假需要提前几天申请？",
    "忘记打卡应该怎么处理？",
  ],
  [
    "文档解读",
    "帮我总结上传文档的核心内容",
    "提取上传文件中的操作步骤",
    "解释上传文件里的技术术语",
  ],
  [
    "数学计算",
    "住 3 晚，每晚 380 元，一共多少钱？",
    "计算 (120 + 80) × 3 ÷ 2",
    "计算 256 × 1024 字节的总量",
  ],
  [
    "文本整理",
    "整理成清单：需求分析、开发、测试",
    "转成表格：接口设计、联调、上线",
    "生成编号列表：安装、配置、运行",
  ],
]
function Drawing({ n }: { n: number }) {
  return (
    <svg
      className="drawing"
      viewBox="0 0 44 44"
      stroke="#273c54"
      strokeWidth="2.15"
      strokeLinecap="round"
      strokeLinejoin="round"
      fill="white"
      aria-hidden="true"
    >
      {
        [
          <g key="a" transform="rotate(-7 22 22)">
            <path
              d="M4 11q10-2 18 4 8-6 18-4v24q-10-2-18 3-9-5-18-3Z"
              fill="#64c8f9"
            />
            <path d="M6 7q8-1 16 5 7-6 16-5l-1 24q-8 0-15 5-8-5-16-5Z" />
            <path d="M22 12v23M11 15l6 2m-6 4 6 2" />
            <path d="M29 5h5v15l-3-3-3 3Z" fill="#ffd46a" />
          </g>,
          <g key="b" transform="rotate(6 22 22)">
            <path d="M7 4h20l8 8v26H7Z" />
            <path d="M27 4v10l8-2M12 13h8M12 19h13M12 25h4" />
            <circle cx="27" cy="26" r="8.5" fill="#ffe391" />
            <path d="m33 32 7 7" strokeWidth="4" />
            <path d="M23 25q1-3 4-3" stroke="white" />
          </g>,
          <g key="c" transform="rotate(-9 22 22)">
            <rect x="8" y="4" width="28" height="36" rx="4" fill="#87dac0" />
            <path d="M12 9h20v8H12Z" />
            <path
              d="M15 23h1m6 0h1m6 0h1m-15 6h1m6 0h1m-8 5h1m6 0h1m6-5v5"
              strokeWidth="3"
            />
          </g>,
          <g key="d" transform="rotate(6 22 22)">
            <rect x="7" y="7" width="28" height="32" rx="3" fill="#cbb5fa" />
            <path d="M10 10h22v26H10Z" />
            <rect x="15" y="4" width="13" height="8" rx="2" fill="#daccfa" />
            <path d="m13 18 2 2 3-4m3 3h7m-15 6 2 2 3-4m3 3h5" />
            <path d="m25 30 11-15 4 3-11 15-6 3z" fill="#ffda75" />
          </g>,
        ][n]
      }
    </svg>
  )
}
export default function Ideas({ pick }: { pick: (q: string) => void }) {
  const [batch, setBatch] = useState(1)
  return (
    <section className="ideas">
      <div className="flex items-center justify-between mb-4">
        <h2 className="flex items-center gap-2">
          <Lightbulb size={20} fill="#ffdf73" />
          试试这样问
        </h2>
        <button
          type="button"
          className="flat text-sm"
          onClick={() => setBatch((batch % 3) + 1)}
        >
          <RefreshCw size={15} />
          换一批
        </button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4">
        {ideas.map((idea, i) => (
          <button
            className={"note note" + i}
            key={i}
            onClick={() => pick(idea[batch])}
          >
            <div className="flex items-center gap-2">
              <Drawing n={i} />
              <b>{idea[0]}</b>
            </div>
            <span>{idea[batch]}</span>
            <ArrowUpRight className="note-arrow" size={17} />
          </button>
        ))}
      </div>
    </section>
  )
}
