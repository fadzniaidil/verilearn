import type {
  ClaimAnalysisRun,
  ParsedDocumentDetail,
  ScoringResult,
  SubmissionDetail,
} from '../../api/submissions'
import { formatBytes } from '../../lib/format'
import type { SubmissionFlow } from '../../lib/submissionFlow'

const primaryButton =
  'mb-0 rounded-[var(--r-sm)] border border-[var(--ink-800)] bg-[var(--ink-800)] px-3.5 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-inverse)] transition-opacity duration-[var(--dur)] hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40'

const secondaryButton =
  'mb-0 rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3.5 py-2 font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text-2)] transition-colors duration-[var(--dur)] hover:border-[var(--line-strong)] hover:text-[var(--text)] disabled:cursor-not-allowed disabled:opacity-40'

/**
 * The work surface for one selected submission. Creating a submission moved to
 * a modal, so this card only ever has one job: show what the next step in the
 * cycle is and give the single control that performs it. Every other control
 * stays available but secondary — a student who wants to re-run analysis can,
 * without having to guess which button is the one they were meant to press.
 */
export function CurrentSubmissionCard(props: {
  flow: SubmissionFlow
  submission: SubmissionDetail
  selectedFile: File | null
  setSelectedFile: (file: File | null) => void
  latestAnalysis: ParsedDocumentDetail | null
  claimAnalysis: ClaimAnalysisRun | null
  scoringResult: ScoringResult | null
  isUploading: boolean
  isAnalyzing: boolean
  isVerifying: boolean
  isScoring: boolean
  canUpload: boolean
  canAnalyze: boolean
  canVerify: boolean
  canScore: boolean
  onUpload: () => void
  onAnalyze: () => void
  onRefreshAnalysis: () => void
  onVerifyReferences: () => void
  onAnalyzeClaims: () => void
  onScoreAndRoute: () => void
}) {
  const { flow, submission, selectedFile, setSelectedFile, latestAnalysis, claimAnalysis, scoringResult } =
    props
  const latestVersion = submission.versions.at(-1) ?? null
  const isResubmission = flow.stage === 'revision' || flow.versionCount > 0

  return (
    <section className="rounded-[var(--r-md)] border border-[var(--line)] bg-[var(--surface)] shadow-[var(--shadow-1)]">
      <header className="border-b border-[var(--line)] px-5 py-4">
        <p className="font-[family-name:var(--font-mono)] text-[0.6875rem] uppercase tracking-[0.14em] text-[var(--text-3)]">
          Next step
        </p>
        <h3 className="mt-1 font-[family-name:var(--font-ui)] text-[1.0625rem] font-semibold tracking-tight text-[var(--text)]">
          {flow.nextAction}
        </h3>
        <p className="mt-1 max-w-[70ch] text-[0.875rem] leading-relaxed text-[var(--text-2)]">
          {flow.definition.meaning}.{' '}
          {flow.stage === 'review'
            ? 'Nothing you upload now changes this round — wait for the decision.'
            : 'Uploading a file always creates a new version; earlier versions and their analyses are kept.'}
        </p>
      </header>

      <div className="px-5 py-5">
        <div className="rounded-[var(--r-sm)] border border-dashed border-[var(--line-strong)] bg-[var(--surface-sunken)] px-4 py-4">
          <label
            className="block font-[family-name:var(--font-ui)] text-[0.8125rem] font-semibold text-[var(--text)]"
            htmlFor="thesis-file-input"
          >
            {isResubmission ? `Upload version ${flow.versionCount + 1}` : 'Upload the first draft'}
          </label>
          <input
            id="thesis-file-input"
            type="file"
            accept=".docx,.pdf,.txt,.md"
            disabled={props.isUploading}
            className="mt-2 w-full rounded-[var(--r-sm)] border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[0.875rem] text-[var(--text-2)] file:mr-3 file:rounded-[var(--r-sm)] file:border-0 file:bg-[var(--ink-800)] file:px-3 file:py-1.5 file:font-[family-name:var(--font-ui)] file:text-[0.8125rem] file:font-semibold file:text-[var(--text-inverse)]"
            onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
          />
          <p className="mt-2 font-[family-name:var(--font-mono)] text-[0.6875rem] text-[var(--text-3)]">
            {selectedFile
              ? `${selectedFile.name} · ${formatBytes(selectedFile.size)}`
              : 'DOCX, PDF, TXT or Markdown · max 50 MB'}
          </p>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          <button
            type="button"
            className={primaryButton}
            disabled={!props.canUpload}
            onClick={props.onUpload}
          >
            {props.isUploading
              ? 'Uploading…'
              : isResubmission
                ? `Submit version ${flow.versionCount + 1}`
                : 'Submit version 1'}
          </button>
          {latestVersion && (
            <button
              type="button"
              className={latestAnalysis ? secondaryButton : primaryButton}
              disabled={!props.canAnalyze}
              onClick={props.onAnalyze}
            >
              {props.isAnalyzing ? 'Analyzing…' : latestAnalysis ? 'Re-run analysis' : 'Run analysis'}
            </button>
          )}
          {latestAnalysis && (
            <button
              type="button"
              className={secondaryButton}
              onClick={props.onAnalyzeClaims}
            >
              {claimAnalysis ? 'Re-run claim analysis' : 'Analyze claims'}
            </button>
          )}
          {latestAnalysis && (
            <button
              type="button"
              className={secondaryButton}
              disabled={!props.canVerify}
              onClick={props.onVerifyReferences}
            >
              {props.isVerifying ? 'Verifying…' : 'Verify references'}
            </button>
          )}
          {latestAnalysis && (
            <button
              type="button"
              className={scoringResult ? secondaryButton : primaryButton}
              disabled={!props.canScore}
              onClick={props.onScoreAndRoute}
            >
              {props.isScoring ? 'Scoring…' : scoringResult ? 'Re-score and route' : 'Score and route'}
            </button>
          )}
          {latestVersion && (
            <button type="button" className={secondaryButton} onClick={props.onRefreshAnalysis}>
              Refresh analysis
            </button>
          )}
        </div>
      </div>
    </section>
  )
}
