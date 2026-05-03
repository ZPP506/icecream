import { useRef, useState, type ChangeEvent, type KeyboardEvent } from 'react'
import { Loader2, Paperclip, Send } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { uploadFile } from '@/api/client'

const ALLOWED = '.pdf,.docx,.xlsx,.pptx,.csv,.txt,.md'

interface Props {
  onSend: (text: string) => void
  disabled?: boolean
}

export function ChatInput({ onSend, disabled }: Props) {
  const textRef = useRef<HTMLTextAreaElement>(null)
  const fileRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  const submit = () => {
    const text = textRef.current?.value.trim() ?? ''
    if (!text || disabled) return
    onSend(text)
    if (textRef.current) textRef.current.value = ''
  }

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  const handleFileChange = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    e.target.value = ''
    setUploadError(null)
    setUploading(true)
    try {
      const { path } = await uploadFile(file)
      if (textRef.current) {
        textRef.current.value = `已上传文件 \`${path}\`，请帮我解析`
        textRef.current.focus()
      }
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : '上传失败')
    } finally {
      setUploading(false)
    }
  }

  const busy = disabled || uploading

  return (
    <div className="border-t px-4 py-3">
      <div className="mx-auto flex max-w-3xl flex-col gap-1">
        <div className="flex items-end gap-2">
          <input
            ref={fileRef}
            type="file"
            accept={ALLOWED}
            className="hidden"
            onChange={handleFileChange}
          />
          <Button
            size="icon"
            variant="ghost"
            onClick={() => fileRef.current?.click()}
            disabled={busy}
            className="shrink-0"
            title="上传文件"
          >
            {uploading ? <Loader2 size={16} className="animate-spin" /> : <Paperclip size={16} />}
          </Button>
          <Textarea
            ref={textRef}
            rows={1}
            placeholder="Message… (Enter to send, Shift+Enter for new line)"
            className="max-h-36 min-h-[44px] resize-none"
            onKeyDown={handleKeyDown}
            disabled={busy}
          />
          <Button size="icon" onClick={submit} disabled={busy} className="shrink-0">
            {disabled ? (
              <Loader2 size={16} className="animate-spin" />
            ) : (
              <Send size={16} />
            )}
          </Button>
        </div>
        {uploadError && (
          <p className="text-xs text-destructive">{uploadError}</p>
        )}
      </div>
    </div>
  )
}
