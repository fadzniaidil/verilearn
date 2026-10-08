-- Main supervisor vs co-supervisor, and advisory comments on a review item.
--
-- The assignment table was already many-to-many, so "one supervisor, many
-- students" and "one student, many supervisors" both worked. What it could not
-- say was which of a student's supervisors holds academic authority. Option A
-- from the design discussion: the main supervisor decides, co-supervisors
-- advise. That distinction has to live in the data, because it is what the
-- decision route authorizes against.

ALTER TABLE student_supervisor_assignments
  ADD COLUMN IF NOT EXISTS role TEXT NOT NULL DEFAULT 'main';

-- Existing rows predate the distinction. Every one of them was created as the
-- student's supervisor, so 'main' is the honest backfill - and the DEFAULT above
-- has already applied it. Where a student somehow carries several active rows,
-- the oldest keeps 'main' and the rest become co-supervisors; that ordering
-- matches _get_active_supervisor_assignment, which took the oldest row.
WITH ranked AS (
  SELECT
    id,
    ROW_NUMBER() OVER (
      PARTITION BY student_id
      ORDER BY created_at ASC, id ASC
    ) AS position
  FROM student_supervisor_assignments
  WHERE is_active
)
UPDATE student_supervisor_assignments a
SET role = 'co',
    updated_at = NOW()
FROM ranked
WHERE ranked.id = a.id
  AND ranked.position > 1;

ALTER TABLE student_supervisor_assignments
  DROP CONSTRAINT IF EXISTS student_supervisor_assignments_role_check;
ALTER TABLE student_supervisor_assignments
  ADD CONSTRAINT student_supervisor_assignments_role_check
  CHECK (role IN ('main', 'co'));

-- Exactly one active main supervisor per student. Partial, so a student may
-- carry any number of co-supervisors and any number of retired assignments.
CREATE UNIQUE INDEX IF NOT EXISTS student_one_active_main_supervisor_idx
  ON student_supervisor_assignments (student_id)
  WHERE is_active AND role = 'main';

CREATE INDEX IF NOT EXISTS student_supervisor_assignments_role_idx
  ON student_supervisor_assignments (role);


-- Advisory notes from a co-supervisor (or the main supervisor) on a queue item.
--
-- expert_decisions.comments is bound to a decision, and only the main supervisor
-- records one. A co-supervisor's advice has nowhere to go without this table.
-- These rows carry no decision authority and never change a submission's status;
-- they are input to the human who decides.
CREATE TABLE IF NOT EXISTS review_comments (
  id TEXT PRIMARY KEY,
  review_queue_item_id TEXT NOT NULL REFERENCES review_queue_items(id),
  submission_id TEXT NOT NULL REFERENCES submissions(id),
  author_user_id TEXT NOT NULL REFERENCES users(id),
  -- The author's relationship to the student at the time of writing. Frozen on
  -- the row: assignments change, and a later reader must still be able to tell
  -- whether a note came from the deciding supervisor or an adviser.
  author_role TEXT NOT NULL CHECK (author_role IN ('main', 'co')),
  body TEXT NOT NULL CHECK (length(trim(body)) > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS review_comments_review_queue_item_id_idx
  ON review_comments (review_queue_item_id);
CREATE INDEX IF NOT EXISTS review_comments_submission_id_idx
  ON review_comments (submission_id);
CREATE INDEX IF NOT EXISTS review_comments_author_user_id_idx
  ON review_comments (author_user_id);
CREATE INDEX IF NOT EXISTS review_comments_created_at_idx
  ON review_comments (created_at);
