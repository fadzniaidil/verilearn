# Student Page Layout Improvement Suggestions

Date: 2026-06-05

## Problem

The current student page feels crowded because too many workflows are visible at the same time:

- Create submission metadata
- Upload a thesis version
- Run analysis, reference verification, scoring, and routing
- View assigned supervisor
- Browse saved submissions
- Inspect submission status and version history
- Load feedback

All of these features are useful for the MVP, but they compete for attention. A student should immediately understand the next action without needing to scan every card.

## Recommended Direction

Redesign the student page around one primary workflow:

1. Select or create a submission.
2. Upload the latest thesis version.
3. Run checks.
4. Review status and feedback.

Keep supervisor assignment, old versions, and detailed analysis visible, but make them secondary.

## Suggested Improvements

### 1. Add a Step-Based Workflow Header

Place a compact progress strip near the top:

- Submission
- Upload
- Analyze
- Feedback

Each step should show status such as `Not started`, `Ready`, `In progress`, `Needs review`, or `Complete`.

This gives students a simple mental model and reduces the need to read every card.

### 2. Combine Create Submission and Upload Into One Main Card

The current `Student Submission` and `Analysis Workflow` cards should become one main task card called `Current Submission`.

Recommended structure:

- If no submission exists: show only the create submission form.
- After submission is created: collapse metadata and show upload controls.
- After upload: show analysis actions.

This avoids showing disabled upload and analysis controls before they are useful.

### 3. Use Progressive Disclosure for Details

Move lower-priority content into collapsible sections or tabs:

- `Details`: thesis metadata and supervisor details.
- `Versions`: uploaded files, Markdown status, and preview actions.
- `Analysis`: citation count, bibliography count, rubric score, risk band, and routing explanation.
- `Feedback`: supervisor comments and revision suggestions.

Students usually need the next action first, not every detail at once.

### 4. Replace Multiple Action Buttons With One Primary Next Action

The page currently shows several workflow buttons together:

- Upload version
- Analyze
- Refresh
- Verify references
- Score and route

Use one emphasized button for the next recommended action, then place less common actions in a secondary menu or smaller button group.

Example:

- Primary: `Upload version`
- Secondary: `Refresh`

Then after upload:

- Primary: `Run analysis`
- Secondary: `Refresh`

Then after analysis:

- Primary: `Verify references`
- Secondary: `Score and route`

This makes the student page feel guided instead of operationally dense.

### 5. Move My Submissions Into a Sidebar or Drawer

`My Submissions` is important, but it does not need equal visual weight with the active task. Use a narrow sidebar, drawer, or compact list.

Suggested list item content:

- Thesis title
- Status badge
- Latest version number

Avoid repeating the status twice in the same item.

### 6. Make Assigned Supervisor Smaller

The assigned supervisor card should become a compact identity row, ideally near the page header or inside `Details`.

Recommended content:

- Supervisor name
- Email
- Active badge

Only show the warning message prominently when no supervisor is assigned, because that blocks submission creation.

### 7. Turn Submission Status Into a Summary Panel

The `Submission Status` card currently contains title, student identity, status, versions, Markdown conversion state, analysis metrics, and scoring details. Split this into:

- A small status summary: current status, latest version, risk band, feedback availability.
- A detailed `Versions` section for file history.
- A detailed `Analysis` section for parser and scoring outputs.

This keeps the dashboard readable while preserving auditability.

### 8. Improve Empty States

Current empty states are factual but not action-oriented. Make them tell the student what to do next.

Examples:

- Instead of `No saved submissions found for this student.`
- Use `No submissions yet. Create your first thesis submission to begin verification.`

- Instead of `No feedback loaded.`
- Use `Feedback will appear after your supervisor reviews a routed submission.`

### 9. Keep Student Language Reassuring

Because VERILEARN supports academic review, avoid wording that makes the AI sound like the final authority.

Recommended wording:

- `Automated checks completed. Supervisor review may still be required.`
- `This issue was flagged for review. Follow your supervisor's feedback before resubmitting.`
- `Low-risk result detected. Final academic judgement remains with the supervisor where required.`

### 10. Mobile Layout Priority

On smaller screens, show sections in this order:

1. Current next action
2. Current submission status
3. Feedback
4. My submissions
5. Supervisor details
6. Version and analysis details

This prevents students from scrolling through administrative information before seeing what they need to do.

## Proposed Page Structure

Recommended high-level layout:

```text
Student Workspace
Progress: Submission -> Upload -> Analyze -> Feedback

[Current Submission / Next Action]
  - Create form OR upload control OR run-check action
  - One primary button
  - One short status message

[Status Summary]
  - Submission status
  - Latest version
  - Risk band
  - Feedback state

[Feedback]
  - Supervisor comments
  - Revision suggestions

[Details Tabs]
  - Metadata
  - Versions
  - Analysis
  - Supervisor

[My Submissions]
  - Compact list or side drawer
```

## MVP Implementation Priority

Start with these changes first:

1. Combine `Student Submission` and `Analysis Workflow` into a single guided card.
2. Add one primary next-action button based on submission state.
3. Move versions and analysis details into tabs or collapsible sections.
4. Compact the assigned supervisor and my submissions cards.
5. Rewrite empty states to be action-oriented.

These changes should reduce visual crowding without changing backend behavior.

## Notes and Risks

- Do not remove version history, analysis traces, Markdown status, rubric score, or feedback evidence; these are required for auditability.
- Do not hide medium-risk, high-risk, low-confidence, or conflicting cases from supervisor review.
- Keep student feedback constructive and avoid implying that automated checks are final academic judgement.
