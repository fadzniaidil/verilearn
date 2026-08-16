export function ProjectLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`project-logo ${compact ? 'project-logo-compact' : ''}`} aria-label="HITL-SVF">
      <svg className="project-logo-mark" viewBox="0 0 48 48" role="img" aria-hidden="true">
        <path d="M24 3 42 10v13c0 11.4-7.2 18.2-18 22C13.2 41.2 6 34.4 6 23V10L24 3Z" fill="currentColor" opacity=".18" />
        <path d="M24 5.5 39.5 11.5V23c0 9.2-5.5 15.3-15.5 19.2C14 38.3 8.5 32.2 8.5 23V11.5L24 5.5Z" fill="none" stroke="currentColor" strokeWidth="2.5" />
        <path d="m15 24 6 6 12-13" fill="none" stroke="currentColor" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {!compact && <div><strong>HITL-SVF</strong><span>Evidence verification</span></div>}
    </div>
  )
}
