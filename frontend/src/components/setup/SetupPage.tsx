import { useNavigate } from 'react-router-dom'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'

const schema = z.object({
  deepseek: z
    .string()
    .min(1, 'DeepSeek API Key 不能为空')
    .startsWith('sk-', { message: 'Key 应以 sk- 开头' }),
  tavily: z
    .string()
    .refine((v) => v === '' || v.startsWith('tvly-'), { message: 'Key 应以 tvly- 开头' })
    .default(''),
})

type FormValues = z.infer<typeof schema>

export function SetupPage() {
  const navigate = useNavigate()
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { deepseek: '', tavily: '' },
  })
  const deepseekValue = useWatch({ control: form.control, name: 'deepseek' })

  async function onSubmit(values: FormValues) {
    try {
      const res = await fetch('/setup/save-keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          anthropic_api_key: '',
          deepseek_api_key: values.deepseek,
          tavily_api_key: values.tavily ?? '',
        }),
      })
      if (!res.ok) throw new Error(await res.text())
      navigate('/')
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'An error occurred'
      form.setError('root', {
        message:
          msg === 'Failed to fetch' ? '网络错误，请检查本地后端是否正在运行。' : msg,
      })
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-background p-6">
      <div className="w-full max-w-md space-y-6">
        <div>
          <h1 className="text-2xl font-bold">欢迎使用 ChatBot-Agent</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            请填写你的 API Key，保存后即可开始使用。
          </p>
        </div>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            <FormField
              control={form.control}
              name="deepseek"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>DeepSeek API Key</FormLabel>
                  <FormControl>
                    <Input type="password" placeholder="sk-..." {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            <FormField
              control={form.control}
              name="tavily"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Tavily API Key（可选）</FormLabel>
                  <FormControl>
                    <Input type="password" placeholder="tvly-..." {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            {form.formState.errors.root && (
              <p className="text-sm text-destructive">
                {form.formState.errors.root.message}
              </p>
            )}
            <Button
              type="submit"
              className="w-full"
              disabled={form.formState.isSubmitting || !deepseekValue}
            >
              {form.formState.isSubmitting ? '保存中...' : '保存并开始'}
            </Button>
          </form>
        </Form>
      </div>
    </div>
  )
}
