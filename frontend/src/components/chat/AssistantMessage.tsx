import { useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { Check, Copy } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const logoSrc = `${import.meta.env.BASE_URL}logo.png`

function CodeBlock({ children, ...props }: React.HTMLAttributes<HTMLPreElement>) {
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
    <div className="group/code relative my-3 overflow-hidden rounded-xl">
      <pre
        ref={ref}
        {...props}
        className={cn('overflow-x-auto !rounded-xl !bg-zinc-950 px-4 py-4 text-xs leading-relaxed', props.className)}
      >
        {children}
      </pre>
      <Button
        variant="ghost"
        size="icon"
        onClick={handleCopy}
        className="absolute right-2 top-2 h-7 w-7 border border-zinc-700 bg-zinc-800 text-zinc-400 opacity-0 transition-all hover:bg-zinc-700 hover:text-zinc-100 group-hover/code:opacity-100"
      >
        {copied ? <Check size={12} /> : <Copy size={12} />}
      </Button>
    </div>
  )
}

interface Props {
  content: string
  streaming?: boolean
}

export function AssistantMessage({ content, streaming = false }: Props) {
  return (
    <div className="px-4 py-5">
      <div className="mx-auto max-w-3xl">
        <div className="mb-2 flex items-center gap-2">
          <img src={logoSrc} alt="" className="h-5 w-5 rounded-full object-cover" />
          <span className="text-xs font-medium text-muted-foreground">雪糕</span>
        </div>
        <div className="prose prose-sm max-w-none dark:prose-invert prose-zinc prose-p:leading-relaxed prose-pre:p-0 prose-pre:bg-transparent prose-code:before:content-none prose-code:after:content-none">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            rehypePlugins={[rehypeHighlight]}
            components={{
              pre: CodeBlock as React.ComponentType<React.HTMLAttributes<HTMLPreElement>>,
            }}
          >
            {content}
          </ReactMarkdown>
          {streaming && (
            <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse bg-foreground/70 align-middle" />
          )}
        </div>
      </div>
    </div>
  )
}
