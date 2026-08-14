export function PageIntro({
  eyebrow,
  title,
  copy,
}: {
  eyebrow: string
  title: string
  copy: string
}) {
  return (
    <div className="page-intro">
      <div>
        <p className="text-xs text-uppercase font-weight-bold text-secondary mb-1">
          {eyebrow}
        </p>
        <h2 className="h3 mb-1">{title}</h2>
        <p className="text-sm text-secondary mb-0">{copy}</p>
      </div>
    </div>
  )
}
