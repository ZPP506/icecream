import { useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { Check, Copy } from 'lucide-react'

function CopyablePreBlock({ children, ...props }: React.HTMLAttributes<HTMLPreElement>) {
  const ref = useRef<HTMLPreElement>(null)
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    const code = ref.current?.textContent ?? ''
    navigator.clipboard.writeText(code).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    })
  }

  return (
    <div className="group relative">
      <pre ref={ref} {...props}>
        {children}
      </pre>
      <button
        onClick={handleCopy}
        className="absolute right-2 top-2 rounded bg-muted/80 p-1 opacity-0 transition-all hover:bg-muted group-hover:opacity-100"
      >
        {copied ? <Check size={12} /> : <Copy size={12} />}
      </button>
    </div>
  )
}

interface Props {
  content: string
  streaming?: boolean
}

export function AssistantMessage({ content, streaming = false }: Props) {
  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] rounded-2xl bg-white px-4 py-3 text-sm shadow-sm text-slate-800">
        <div className="prose prose-sm max-w-none prose-slate">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeHighlight]}
            components={{ pre: CopyablePreBlock as React.ComponentType<React.HTMLAttributes<HTMLPreElement>> }}
          >
            {content}
          </ReactMarkdown>
        </div>
        {streaming && (
          <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-foreground/70" />
        )}
      </div>
    </div>
  )
}
