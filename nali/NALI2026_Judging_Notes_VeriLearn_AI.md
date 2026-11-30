# VeriLearn AI — NALI 2026 Judging Notes (Gold Medal Prep)

> Working notes for the presenters. Every claim below traces to the extended
> abstract, poster, slides, or the running VERILEARN system in this repository.
> Pilot numbers come from the extended abstract (n = 25, two cycles, FYP2).

---

## 0. The one-sentence pitch (memorise this)

**"VeriLearn AI turns every AI-hallucination alert into a learning moment: AI
flags the risk, the system checks the evidence, the student verifies and
reflects, and the supervisor decides only the cases that truly need an expert —
and in our pilot, fake citations fell 81% and high-risk escalations fell from 13
to 2."**

The 30-second version adds: *"It is not an AI detector. It does not ask 'did
you use AI?' It asks 'is your evidence real, reliable, and does it support your
claim?' — and it teaches students to answer that themselves."*

---

## 1. Rubric map — where each mark is won

| # | Criterion | Weight | Our strongest evidence | Where judges see it |
|---|---|---|---|---|
| 1 | Extended Abstract | 10% | Clear problem → objectives → NALI approach → process → findings → honest limits | Abstract document |
| 2 | Poster | 15% | Six-stage cycle visual, traffic-light routing, 5-indicator results table | Poster |
| 3 | Novelty | 10% | Not a detector, not a proofreader; alert = start of learning; explicit Human–AI role separation | Poster + talk |
| 4 | Creativity | 10% | Four verification questions; traffic-light metaphor; circular loop that closes only after reflection | Poster + demo |
| 5 | Innovativeness | 10% | Integrates 5 fragmented practices; shifts teaching from post-submission correction to pre-submission learning | Talk |
| 6 | Applicability | 10% | Modular, works with existing rubric/LMS, discipline-configurable thresholds, working software | Live demo |
| 7 | **Impact on Student Learning** | **20%** | 81% ↓ fake citations, 77% ↓ weak sources, 45% ↑ rubric, 13→2 escalations, 2.6→4.7 reflections | Results table, raw counts |
| 8 | Presentation | 15% | Confident delivery, live working system, honest limitations | Delivery |

**Priority:** Impact (20%) + Poster (15%) + Presentation (15%) = **50% of the
score**. Spend the most rehearsal time on telling the impact story clearly and
on a clean live demo.

---

## 2. Criterion-by-criterion talking points

### 2.1 Extended Abstract (10%)

What judges look for: subject, context, background, coherent link to purpose.

- **Subject:** students uncritically accepting fabricated or weak AI-generated
  evidence in academic writing.
- **Context:** generative AI is now routine in FYP and thesis writing; fluent
  output hides fake citations and unsupported claims.
- **Background/theory:** feedback literacy (Carless & Boud, 2018),
  self-regulated learning (Panadero, 2017), AI literacy (Ng et al., 2021),
  UNESCO guidance on human agency (Miao & Holmes, 2023).
- **Coherent link:** the educational loss is not only a wrong reference — it is
  the missed chance to build *source judgement*. So the intervention is built
  around making the student exercise that judgement.
- **Say aloud if asked:** "Our abstract states the limits openly — one class,
  two cycles, no comparison group — so every number is a within-pilot change,
  not a causal effect size."

### 2.2 Poster (15%)

Checklist before the event:

- [ ] Title readable from 3 metres; one-line value statement under it.
- [ ] The six-stage cycle is the visual centre (eye lands there first).
- [ ] Traffic-light colours used consistently: green = student revision, amber
      = guided verification, red = supervisor review.
- [ ] Results shown as big numbers (81% / 77% / 45% / 13→2 / 2.6→4.7), not
      buried in a paragraph.
- [ ] The four verification questions visible as a box.
- [ ] "Human–AI role separation" strip: AI flags → System checks → Student
      verifies → Supervisor decides.
- [ ] A QR code to the demo video / slides.
- [ ] A small "Limitations & next steps" box — judges reward honesty.
- [ ] Logos, authors, affiliation, contact email.

Walking a judge through the poster (60 seconds): *Problem (top-left) →
cycle (centre) → routing (traffic light) → results (big numbers) → next
steps (bottom-right).*

### 2.3 Novelty (10%) — "original ideas beyond existing practice"

What exists today, and why we are different:

| Existing practice | What it does | What it misses | VeriLearn AI |
|---|---|---|---|
| AI-text detectors (Turnitin AI, GPTZero) | Guesses *whether* AI wrote text | Punitive, false positives, teaches nothing | Never judges authorship; judges **evidence** |
| Reference managers (Zotero, Mendeley) | Formats citations | Does not check a citation is real or supports the claim | Checks existence via Crossref/DOI **and** claim support |
| Grammar/proofreading AI | Fixes language | Silent on evidence quality | Focuses on evidence quality |
| Manual supervisor checking | Expert judgement | Every reference, every draft — does not scale | Supervisor sees **only** high-risk cases |

**Novel core:** a deliberate *division of responsibility* —
AI flags patterns → automated checks gather evidence → student makes and
justifies the decision → supervisor rules on critical cases. The alert is the
**beginning** of learning, not the verdict.

### 2.4 Creativity (10%) — "imaginative, new perspectives"

- **Four questions every student can remember:**
  1. Is the citation real?
  2. Is the claim supported by the cited evidence?
  3. Is the source reliable?
  4. What must be revised?
- **Traffic-light routing** turns a technical risk score into a clear action a
  student understands instantly.
- **Circular cycle that only closes after reflection** — improvement becomes
  visible to both learner and educator.
- **Revision is a new version, never an overwrite** — the student's growth is
  recorded draft-by-draft, which makes learning itself auditable.

### 2.5 Innovativeness (10%) — "transforms conventional practice"

Five usually-fragmented practices integrated in one loop:

1. AI-use disclosure checklist
2. AI-supported evidence-risk screening
3. Reference existence & reliability checks (Crossref / DOI)
4. Risk-based human escalation
5. Rubric-linked reflection

Two transformations to name explicitly:

- **Timing:** from *post-submission correction* → *pre-submission learning*.
- **Supervisor role:** from *checking every reference* → *validating the cases
  where disciplinary expertise matters most*.

### 2.6 Applicability (10%) — "effectiveness, practicality, consistent application"

- **It already runs.** VERILEARN is a working web system (React + FastAPI +
  PostgreSQL) with student, supervisor and admin workspaces.
- **Low integration overhead:** works beside the existing LMS and the course's
  existing rubric; does not replace them.
- **Discipline-configurable:** risk thresholds and source criteria can be tuned
  per discipline.
- **Provider-independent:** AI runs through a locally signed-in CLI (Claude Code
  or Codex), selectable by the admin. No API key stored, and the pedagogy does
  not depend on one vendor.
- **Transferable to:** FYP, postgraduate theses, literature reviews, lab
  reports, design reports — any evidence-based assignment.
- **Consistent application:** same rubric and decision criteria across cycles;
  every decision logged in an audit trail.
- **Low-tech fallback:** the checklist, four questions, rubric and reflection
  prompts work on paper even without the software — so any lecturer can adopt
  the pedagogy tomorrow.

### 2.7 Impact on Student Learning (20%) — THE criterion

Pilot: 25 FYP2 students, two cycles, same rubric both cycles.

| Indicator | Result | What it means for learning |
|---|---|---|
| Fake citations | **↓ 81%** | Students now check a source exists before citing it |
| Weak / unreliable sources | **↓ 77%** | Better judgement about authority and suitability |
| Evidence-verification rubric | **↑ 45%** | Claims better aligned with sources; verification documented |
| High-risk escalations | **13 (52%) → 2 (8%)**, ↓ 84% | Fewer avoidable risks; supervisor attention more targeted |
| Reflection submissions | **2.6 ± 0.9 → 4.7 ± 0.8**, ↑ 81% | Students explain and own their evidence decisions |

How to tell it (story, not table):

> "In cycle one, more than half the class — 13 of 25 — had evidence risky
> enough to need a supervisor. In cycle two, only 2 did. That did not happen
> because the AI got better. It happened because the students got better at
> checking."

Link each number to a learning outcome: **source literacy, AI literacy,
academic integrity, reflective judgement, learner agency.**

**Bring the raw counts.** The abstract itself recommends retaining raw counts
behind every percentage. Have a one-page appendix with cycle-1 and cycle-2
counts for fake citations, weak sources, mean rubric scores, so any
percentage can be checked on the spot. *(Fill in from the pilot data sheet.)*

| Indicator | Cycle 1 (raw) | Cycle 2 (raw) | Change |
|---|---|---|---|
| Fake citations | ___ | ___ | −81% |
| Weak sources | ___ | ___ | −77% |
| Mean rubric score (out of __) | ___ | ___ | +45% |
| High-risk cases | 13 | 2 | −84.6% |
| Reflection submissions (mean ± SD) | 2.6 ± 0.9 | 4.7 ± 0.8 | +80.8% |

### 2.8 Presentation (15%)

- Structure: **Hook → Problem → Solution (cycle) → Live demo → Impact →
  Applicability → Limits & next steps → Close.**
- Speaker split: one presents pedagogy and impact; one drives the demo.
- Pace: one idea per slide; pause after each big number.
- Engagement: open with a question to the judges (see hook below).
- Aids: slides (`verilearn-nali2026-slides.html`), poster, live system,
  backup recorded video (`docs/demo/record-walkthrough.mjs`), printed
  one-page handout.

---

## 3. Presentation script (≈ 7 minutes)

**[0:00 — Hook, 30s]**
"Here is a reference from a real student draft. It has authors, a journal, a
year, even a DOI. It looks perfect. It does not exist. AI made it up — and the
student never checked. Our question was not *how do we catch this student*.
It was *how do we teach every student to catch this themselves*."

**[0:30 — Problem, 45s]**
Generative AI writes fluently but fabricates citations and overstates claims.
Detectors judge authorship, punish, and teach nothing. Supervisors cannot check
every reference in every draft. The real loss is source judgement.

**[1:15 — Solution: the cycle, 75s]**
Walk the six stages: Submission (draft + references + AI-use checklist) → AI
verification → Reference crawler & Crossref/DOI check → Risk routing (green /
amber / red) → Supervisor review of red cases only → Student reflection &
revision → resubmit as a new version.
Name the four questions. Name the role split: *AI flags, students verify,
supervisors decide.*

**[2:30 — Live demo, 2 min]** (see section 4)

**[4:30 — Impact, 75s]**
Results table, then the 13→2 story. "Students got better at checking."

**[5:45 — Applicability, 45s]**
Modular, works with existing rubric and LMS, any evidence-based course,
provider-independent, paper-based fallback.

**[6:30 — Honest limits & next steps, 20s]**
"One class, two cycles, no control group — preliminary and descriptive. Next:
a multi-course study measuring transfer, inter-rater reliability, retention and
supervisor time saved."

**[6:50 — Close, 10s]**
"AI should not replace academic judgement. VeriLearn AI makes students
practise it."

---

## 4. Live demo flow (2 minutes, rehearse 5×)

1. **Student login** → upload `docs/demo/demo-thesis.md` draft with references
   and the AI-use checklist. Point out: *versioned submission*.
2. **Run verification** → citations extracted, references checked against
   Crossref/DOI. Show one **fabricated reference flagged** ("not found") and
   one **verified** reference.
3. **Rubric score 0–20** (Existence, Credibility, Relevance, Accuracy, 0–5
   each) → risk band (0–8 high, 9–14 medium, 15–20 low).
4. **Supervisor login** → review queue shows only flagged items, prioritised.
   Open one: citation, source metadata, AI explanation, rubric score,
   confidence and decision controls on one screen. Make a decision with a
   comment → audit event logged.
5. **Back to student** → feedback explains the issue *without* claiming AI
   authority; student revises and resubmits → **new version, old record kept**.

Backup: if Wi-Fi/CLI fails, play the recorded walkthrough. Never debug live.

---

## 5. Anticipated questions & model answers

### A. Novelty & positioning

**Q1. How is this different from Turnitin's AI detector?**
Turnitin asks *who wrote it*. We ask *is the evidence real, reliable and does
it support the claim?* Detectors are punitive and give a probability with
false positives; we never accuse anyone of AI use. We encourage disclosure and
turn each alert into a verification task the student performs.

**Q2. Isn't this just a citation checker?**
A citation checker stops at "found / not found". We add claim–evidence
alignment, risk routing to the right level of human, and a mandatory reflection
before the cycle closes. The checking is the trigger; the learning loop is the
innovation.

**Q3. Why not simply ban generative AI?**
Bans are unenforceable and leave students unprepared for workplaces that use
AI. UNESCO guidance emphasises human agency and evaluating AI output. We teach
responsible use instead of pretending it isn't happening.

**Q4. What exactly is new — the software or the pedagogy?**
The pedagogy: explicit Human–AI role separation plus rubric-linked reflection
in a closed loop. The software makes it scalable and auditable, but the
checklist, four questions and rubric work on paper too.

### B. Technical credibility

**Q5. How do you know a citation is fake?**
We extract the bibliography, then look each reference up in Crossref by DOI or
by title/author/year. Mismatched or missing records lower the Existence score.
Results are cached for auditability. Missing or uncertain results are never
auto-rejected — they are routed to human review.

**Q6. What if Crossref doesn't index the source (books, local journals,
Malay-language sources)?**
"Not found" is treated as *uncertain*, not *fake*. It routes to guided
verification or the supervisor, and the student can provide evidence (link,
ISBN, scan). The connectors are configurable so other databases can be added.

**Q7. Doesn't the AI itself hallucinate when checking?**
That is exactly why AI is only a "first-line risk scout". Existence checks are
deterministic database lookups, not AI opinions. AI assessments are structured,
validated, and any low-confidence or conflicting signal goes to a human. AI
never makes the final decision on flagged cases.

**Q8. What is the rubric?**
0–20: Existence, Credibility, Relevance, Accuracy, each 0–5. 0–8 high risk,
9–14 medium, 15–20 low. Only low risk *with* high confidence is auto-approved
and logged; any conflict between signals goes to the supervisor.

**Q9. Student data privacy — are you sending theses to AI companies?**
The system is designed to avoid sending full thesis content to third parties
unless explicitly configured. AI runs through a locally signed-in CLI chosen by
the admin, the system stores no API keys, and reference lookups send only
bibliographic metadata to Crossref. Institutions can choose an approved AI
provider.

**Q10. Which AI model do you use? Are you locked in?**
The admin selects the provider (Claude Code CLI or Codex CLI). The pedagogy is
provider-independent — swap the model, keep the cycle.

**Q11. Can it detect a real paper cited for a claim it does not support?**
That is the "claim supported?" question. The system extracts the claim and its
citation and gives a structured AI assessment of alignment, flagged for the
student to verify against the source. Deep semantic entailment is on our
roadmap; currently the human makes the final alignment judgement — by design.

**Q12. Is everything traceable?**
Yes. Every draft is a version (never overwritten), every analysis tied to a
version, every supervisor decision stored with comment, timestamp, type and an
audit event.

### C. Impact & evidence (expect the hardest questions here)

**Q13. 25 students is small. Why should we believe the results?**
We agree it is preliminary, and we say so in the abstract. But the changes are
large and consistent across five independent indicators, measured with the
same rubric in both cycles. We report raw counts so each figure can be checked,
and the next step is a multi-course study.

**Q14. Without a control group, how do you know the improvement isn't just
students getting better naturally between cycles?**
We cannot claim causality and we don't. What we can say is that the specific
behaviours the intervention targets — checking existence, judging source
quality, reflecting — are the ones that changed most. A comparison-group study
is planned.

**Q15. Couldn't students just learn to game the checker?**
To "game" it they must cite sources that exist, are credible, and support the
claim — which is the learning goal. Reflection also requires them to explain
*why* they kept or replaced a source, which can't be faked by tool tricks.

**Q16. How did you measure "fake citations"?**
A citation counted as fake when no matching record could be found and the
student/supervisor could not produce the source. (Have the exact operational
definition and raw counts on the appendix sheet.)

**Q17. How was the rubric score improvement calculated?**
Mean evidence-verification rubric score cycle 2 vs cycle 1, same rubric, same
criteria, relative change = 45%. (Show raw means.)

**Q18. Did students actually learn, or just rely on the tool more?**
The tool flags; the student must verify and justify. Reflection submissions
rose from 2.6 to 4.7 — students were explaining their decisions more, not
less. The final verification step is always human.

**Q19. What did students say?**
Prepare 2–3 short anonymised quotes from reflections (e.g. "I didn't know AI
could invent a DOI…"). Judges remember quotes.

**Q20. Does it save supervisors time?**
High-risk escalations fell from 13 to 2, so attention became targeted. We have
not yet measured actual time saved, so we don't claim it — it's a planned
measurement.

**Q21. Is the impact sustainable beyond the pilot?**
The behaviour is a habit (four questions) not a tool dependency; the loop
repeats every submission; and versioned records show whether improvement
persists across drafts. Retention is in the next study.

### D. Applicability & scale

**Q22. Can other faculties use it?**
Yes — any evidence-based assignment. Thresholds and source-quality criteria are
configurable per discipline; humanities can weight books and archives
differently from engineering.

**Q23. What does a lecturer need to start?**
Minimum: the checklist, four questions, rubric and reflection prompt (paper or
LMS). Full version: the VERILEARN web system plus a signed-in AI CLI.

**Q24. Cost?**
Built on an open-source stack (React, FastAPI, PostgreSQL); Crossref is free.
The only variable cost is the institution's AI subscription, which many already
have.

**Q25. Does it integrate with the LMS (e.g. Moodle)?**
It works alongside it today; LMS integration is in the toolkit roadmap.

**Q26. What happens for 500 students?**
Automated checks scale; caching avoids repeated lookups; supervisors only see
the red queue. The pilot showed that queue shrinking as students improved.

**Q27. Commercialisation / IP?**
Classroom-validated prototype; next stage is a reusable toolkit and software
copyright registration.

### E. Ethics & fairness

**Q28. Can the AI unfairly fail a student?**
No. The AI cannot make an irreversible decision on a flagged case. Medium,
high, low-confidence or conflicting cases always go to a human. Feedback is
worded as guidance, not academic verdict.

**Q29. Does this discourage honest AI disclosure?**
The opposite — disclosure is part of submission and is not penalised. We
verify evidence, not authorship, so honesty has no downside.

**Q30. What about students with low AI or digital literacy?**
The four questions and traffic-light system are deliberately simple; a class
calibration activity verifies a fake, a weak and a credible source together
first. Accessibility across experience levels is in the next study.

### F. Curveballs

**Q31. What was the hardest problem you faced?**
Not over-trusting our own AI. We had to design so that uncertain results go to
humans, and so the system never tells a student "this is false" — only "this
needs checking, here's why."

**Q32. If you had to remove one stage, which?**
None can go without breaking the loop — but if pushed, the software screening
can be manual; reflection can never be removed, because that's where learning
happens.

**Q33. What would you do differently?**
Collect raw counts and timing data from the start, and run a parallel
comparison class.

**Q34. How does this align with NALI themes?**
It makes Human–AI synergy visible, teachable and assessable — AI does the
scouting, humans keep the judgement.

**Q35. In one sentence, why gold?**
Because it combines a genuinely new Human–AI pedagogy, a working system, and
measured student-learning gains across five indicators — while being honest
about its limits.

---

## 6. Weak spots and how to defuse them

| Weak spot | Defuse with |
|---|---|
| Small n, no control | Say it first, before they do; show raw counts; name the planned study |
| "Just a checker" | Lead with role separation + reflection, not with Crossref |
| Supervisor time not measured | Claim targeting, not time saving |
| Claim–evidence analysis is not full semantic | Frame as deliberate: humans judge alignment |
| AI dependency | Paper-based fallback; provider-independent |
| Crossref coverage gaps | "Not found" = uncertain → human, never auto-fail |

---

## 7. Day-of checklist

- [ ] Backend + frontend running; demo accounts tested that morning
- [ ] AI CLI signed in on the demo laptop; Crossref reachable
- [ ] Recorded demo video on desktop (offline)
- [ ] Slides offline copy
- [ ] Printed poster + 10 one-page handouts with QR code
- [ ] Raw-count appendix sheet
- [ ] 2–3 student reflection quotes
- [ ] Both presenters can answer Q5, Q8, Q13, Q14, Q28 without notes
- [ ] Timer: finish at 6:45 to leave room

---

## 8. Closing lines to remember

- "AI flags. Students verify. Supervisors decide."
- "We don't ask *did you use AI?* We ask *is your evidence real?*"
- "13 to 2 — not because the AI got better, but because the students did."
