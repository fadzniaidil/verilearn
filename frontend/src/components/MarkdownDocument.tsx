import { useEffect, useId, useState } from 'react'
import katexStyles from 'katex/dist/katex.min.css?inline'
import Markdown from 'react-markdown'
import rehypeKatex from 'rehype-katex'
import remarkGfm from 'remark-gfm'
import remarkMath from 'remark-math'

function MermaidDiagram({ source }: { source: string }) {
  const reactId = useId().replaceAll(':', '')
  const [svg, setSvg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    void import('mermaid').then(({ default: mermaid }) => {
      mermaid.initialize({
        startOnLoad: false,
        securityLevel: 'strict',
        theme: 'neutral',
        fontFamily: 'inherit',
      })
      return mermaid.render(`mermaid-${reactId}`, source)
    })
      .then((result) => {
        if (active) setSvg(result.svg)
      })
      .catch((reason: unknown) => {
        if (active) setError(reason instanceof Error ? reason.message : 'Diagram syntax could not be rendered.')
      })
    return () => { active = false }
  }, [reactId, source])

  if (error) {
    return (
      <div className="markdown-diagram-error" role="note">
        <p>Diagram preview unavailable: {error}</p>
        <pre><code>{source}</code></pre>
      </div>
    )
  }
  if (!svg) return <p className="markdown-diagram-loading">Rendering diagram…</p>
  return <div className="markdown-diagram" dangerouslySetInnerHTML={{ __html: svg }} />
}

export function MarkdownDocument({ content }: { content: string }) {
  return (
    <>
      <style>{katexStyles}</style>
      <Markdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
        components={{
          code({ className, children, ...properties }) {
            const language = /language-([\w-]+)/.exec(className ?? '')?.[1]
            const source = String(children).replace(/\n$/, '')
            if (language === 'mermaid') return <MermaidDiagram source={source} />
            return <code className={className} {...properties}>{children}</code>
          },
        }}
      >
        {content}
      </Markdown>
    </>
  )
}
