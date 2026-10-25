import json
import re
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from psycopg import Connection

from app.core.config import settings
from app.schemas.submissions import (
    SubmissionCreate,
    SubmissionDetail,
    SubmissionList,
    ThesisVersion,
)
from app.services.parsing.markdown_converter import convert_to_markdown, write_markdown

ALLOWED_THESIS_EXTENSIONS = {".docx", ".pdf", ".txt", ".md"}
UPLOAD_CHUNK_SIZE = 1024 * 1024


def _new_id() -> str:
    return str(uuid4())


def _safe_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("._")
    return cleaned or "upload.bin"


def _write_validated_upload(file: UploadFile, target_path: Path) -> int:
    file_size = 0
    try:
        with target_path.open("wb") as output:
            while chunk := file.file.read(UPLOAD_CHUNK_SIZE):
                file_size += len(chunk)
                if file_size > settings.max_upload_size_bytes:
                    raise ValueError(
                        f"Thesis draft exceeds the {settings.max_upload_size_bytes // (1024 * 1024)} MB upload limit."
                    )
                output.write(chunk)
        if file_size == 0:
            raise ValueError("Thesis draft cannot be empty.")
        return file_size
    except Exception:
        target_path.unlink(missing_ok=True)
        raise


def _username_from_email(email: str) -> str:
    return email.strip().lower()


def _upsert_user(
    connection: Connection,
    *,
    name: str,
    email: str,
    role: str,
) -> str:
    existing = connection.execute(
        "SELECT id FROM users WHERE email = %s",
        (email,),
    ).fetchone()
    if existing:
        user_id = existing["id"]
        connection.execute(
            """
            UPDATE users
            SET name = %s,
                role = %s,
                username = COALESCE(username, %s),
                updated_at = NOW()
            WHERE id = %s
            """,
            (name, role, _username_from_email(email), user_id),
        )
        return user_id

    user_id = _new_id()
    connection.execute(
        """
        INSERT INTO users (id, username, name, email, role, password_hash)
        VALUES (%s, %s, %s, %s, %s, 'disabled')
        """,
        (user_id, _username_from_email(email), name, email, role),
    )
    return user_id


def _assign_student_to_supervisor(
    connection: Connection,
    *,
    student_id: str,
    supervisor_id: str,
    assigned_by_user_id: str | None,
) -> None:
    """Attach a supervisor named on the submission payload to the student.

    The first supervisor a student acquires becomes the main one; any later
    addition through this path is a co-supervisor. This route must never move
    academic authority away from a sitting main supervisor - that is an admin
    act, done deliberately through the admin assignment route.
    """
    has_main = connection.execute(
        """
        SELECT 1 FROM student_supervisor_assignments
        WHERE student_id = %s AND is_active AND role = 'main' AND supervisor_id <> %s
        """,
        (student_id, supervisor_id),
    ).fetchone()
    role = "co" if has_main else "main"

    connection.execute(
        """
        INSERT INTO student_supervisor_assignments (
          id,
          student_id,
          supervisor_id,
          role,
          assigned_by_user_id
        )
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (student_id, supervisor_id) DO UPDATE
        SET is_active = TRUE,
            updated_at = NOW()
        """,
        (_new_id(), student_id, supervisor_id, role, assigned_by_user_id),
    )


def _get_main_supervisor_id(
    connection: Connection,
    *,
    student_id: str,
) -> str | None:
    """The supervisor who will hold academic authority over this submission.

    Only the main supervisor is stamped onto the submission: that column is what
    the decision route authorizes against. Co-supervisors are resolved at read
    time from the assignment table, so adding or removing an adviser never
    rewrites a draft's history.
    """
    row = connection.execute(
        """
        SELECT supervisor_id
        FROM student_supervisor_assignments
        WHERE student_id = %s AND is_active = TRUE AND role = 'main'
        LIMIT 1
        """,
        (student_id,),
    ).fetchone()
    if row is None:
        return None
    return row["supervisor_id"]


def _insert_audit_event(
    connection: Connection,
    *,
    actor_user_id: str | None,
    entity_type: str,
    entity_id: str,
    action: str,
    details: dict,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_events (
          id, actor_user_id, entity_type, entity_id, action, details_json
        )
        VALUES (%s, %s, %s, %s, %s, %s::jsonb)
        """,
        (_new_id(), actor_user_id, entity_type, entity_id, action, json.dumps(details)),
    )


def create_submission(
    connection: Connection,
    payload: SubmissionCreate,
    *,
    student_id: str | None = None,
) -> SubmissionDetail:
    """Create a submission for a student.

    `student_id` comes from the authenticated session. It is the authority on
    who owns the draft: the name and email in the payload are display metadata
    and must not be able to file a submission under another student's identity.
    It stays optional so the service can still be driven directly in tests and
    scripts, where there is no session to read.
    """
    with connection.transaction():
        if student_id is None:
            student_id = _upsert_user(
                connection,
                name=payload.student_name,
                email=payload.student_email,
                role="student",
            )

        if payload.supervisor_email:
            named_supervisor_id = _upsert_user(
                connection,
                name=payload.supervisor_name or payload.supervisor_email,
                email=payload.supervisor_email,
                role="supervisor",
            )
            _assign_student_to_supervisor(
                connection,
                student_id=student_id,
                supervisor_id=named_supervisor_id,
                assigned_by_user_id=None,
            )

        # Resolved after any payload-named assignment, and always from the
        # assignment table rather than the payload: naming a co-supervisor on the
        # form must not make them the one who decides.
        supervisor_id = _get_main_supervisor_id(connection, student_id=student_id)
        if supervisor_id is None:
            raise ValueError(
                "Student must have an active main supervisor before submission."
            )

        submission_id = _new_id()
        connection.execute(
            """
            INSERT INTO submissions (
              id, student_id, supervisor_id, title, programme, status
            )
            VALUES (%s, %s, %s, %s, %s, 'draft')
            """,
            (
                submission_id,
                student_id,
                supervisor_id,
                payload.title,
                payload.programme,
            ),
        )
        _insert_audit_event(
            connection,
            actor_user_id=student_id,
            entity_type="submission",
            entity_id=submission_id,
            action="created",
            details={"title": payload.title},
        )

    return get_submission(connection, submission_id)


def get_submission(connection: Connection, submission_id: str) -> SubmissionDetail:
    row = connection.execute(
        """
        SELECT
          s.id,
          s.student_id,
          s.title,
          s.programme,
          s.status,
          s.current_version_id,
          s.created_at,
          s.updated_at,
          s.supervisor_id,
          student.name AS student_name,
          student.email AS student_email,
          supervisor.name AS supervisor_name,
          supervisor.email AS supervisor_email
        FROM submissions s
        JOIN users student ON student.id = s.student_id
        LEFT JOIN users supervisor ON supervisor.id = s.supervisor_id
        WHERE s.id = %s
        """,
        (submission_id,),
    ).fetchone()
    if row is None:
        raise KeyError(submission_id)

    version_rows = connection.execute(
        """
        SELECT
          id,
          version_number,
          original_filename,
          file_mime_type,
          file_size_bytes,
          upload_status,
          markdown_path,
          markdown_status,
          markdown_engine,
          markdown_warnings,
          markdown_error,
          verification_state,
          verification_started_at,
          verification_finished_at,
          verification_error,
          uploaded_at
        FROM thesis_versions
        WHERE submission_id = %s
        ORDER BY version_number ASC
        """,
        (submission_id,),
    ).fetchall()

    return SubmissionDetail(
        id=row["id"],
        student_id=row["student_id"],
        title=row["title"],
        programme=row["programme"],
        status=row["status"],
        current_version_id=row["current_version_id"],
        student_name=row["student_name"],
        student_email=row["student_email"],
        supervisor_id=row["supervisor_id"],
        supervisor_name=row["supervisor_name"],
        supervisor_email=row["supervisor_email"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        versions=[ThesisVersion(**version) for version in version_rows],
    )


def list_submissions_for_student(
    connection: Connection,
    student_id: str,
) -> SubmissionList:
    exists = connection.execute(
        "SELECT 1 FROM users WHERE id = %s AND role = 'student'",
        (student_id,),
    ).fetchone()
    if exists is None:
        raise KeyError(student_id)

    rows = connection.execute(
        """
        SELECT id
        FROM submissions
        WHERE student_id = %s
        ORDER BY created_at DESC
        """,
        (student_id,),
    ).fetchall()
    return SubmissionList(
        items=[get_submission(connection, row["id"]) for row in rows],
    )


def list_submissions_for_supervisor(
    connection: Connection,
    supervisor_id: str,
) -> SubmissionList:
    exists = connection.execute(
        "SELECT 1 FROM users WHERE id = %s AND role = 'supervisor'",
        (supervisor_id,),
    ).fetchone()
    if exists is None:
        raise KeyError(supervisor_id)

    rows = connection.execute(
        """
        SELECT id
        FROM submissions
        WHERE supervisor_id = %s
        ORDER BY created_at DESC
        """,
        (supervisor_id,),
    ).fetchall()
    return SubmissionList(
        items=[get_submission(connection, row["id"]) for row in rows],
    )


def create_thesis_version(
    connection: Connection,
    *,
    submission_id: str,
    file: UploadFile,
) -> SubmissionDetail:
    original_filename = file.filename or ""
    suffix = Path(original_filename).suffix.lower()
    if suffix not in ALLOWED_THESIS_EXTENSIONS:
        supported = ", ".join(sorted(ALLOWED_THESIS_EXTENSIONS))
        raise ValueError(f"Unsupported thesis file type. Upload one of: {supported}.")

    target_path: Path | None = None
    markdown_path: Path | None = None
    # A session advisory lock covers both filesystem work and the database
    # insert, preventing two requests from choosing the same version number.
    connection.execute("SELECT pg_advisory_lock(hashtext(%s))", (submission_id,))
    try:
        with connection.transaction():
            # Serialize uploads for one submission so concurrent requests cannot
            # allocate the same immutable version number.
            submission = connection.execute(
                """
                SELECT s.id, s.student_id
                FROM submissions s
                WHERE s.id = %s
                FOR UPDATE
                """,
                (submission_id,),
            ).fetchone()
            if submission is None:
                raise KeyError(submission_id)

            next_version_row = connection.execute(
                """
                SELECT COALESCE(MAX(version_number), 0) + 1 AS next_version
                FROM thesis_versions
                WHERE submission_id = %s
                """,
                (submission_id,),
            ).fetchone()
            version_number = int(next_version_row["next_version"])
            version_id = _new_id()
            safe_name = _safe_filename(original_filename)
            target_dir = settings.upload_dir / submission_id / f"v{version_number}"
            target_dir.mkdir(parents=True, exist_ok=True)
            target_path = target_dir / f"{version_id}_{safe_name}"
            file_size = _write_validated_upload(file, target_path)
            relative_path = str(target_path)
            markdown_path, markdown_status, markdown_error, markdown_engine, markdown_warnings = _convert_upload_to_markdown(
                target_path=target_path,
                version_id=version_id,
                safe_name=safe_name,
                original_filename=original_filename,
                mime_type=file.content_type,
            )

        connection.execute(
            """
            INSERT INTO thesis_versions (
              id,
              submission_id,
              version_number,
              original_filename,
              file_path,
              file_mime_type,
              file_size_bytes,
              upload_status,
              markdown_path,
              markdown_status,
              markdown_engine,
              markdown_warnings,
              markdown_error,
              created_by
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 'uploaded', %s, %s, %s, %s::jsonb, %s, %s)
            """,
            (
                version_id,
                submission_id,
                version_number,
                file.filename or safe_name,
                relative_path,
                file.content_type,
                file_size,
                str(markdown_path) if markdown_status == "converted" else None,
                markdown_status,
                markdown_engine,
                json.dumps(markdown_warnings),
                markdown_error,
                submission["student_id"],
            ),
        )
        connection.execute(
            """
            UPDATE submissions
            SET status = 'uploaded',
                current_version_id = %s,
                updated_at = NOW()
            WHERE id = %s
            """,
            (version_id, submission_id),
        )
        _insert_audit_event(
            connection,
            actor_user_id=submission["student_id"],
            entity_type="thesis_version",
            entity_id=version_id,
            action="uploaded",
            details={
                "submission_id": submission_id,
                "version_number": version_number,
                "filename": file.filename,
                "file_size_bytes": file_size,
                "markdown_status": markdown_status,
                "markdown_path": str(markdown_path) if markdown_status == "converted" else None,
                "markdown_engine": markdown_engine,
                "markdown_warnings": markdown_warnings,
                "markdown_error": markdown_error,
            },
        )
    except Exception:
        if target_path is not None:
            target_path.unlink(missing_ok=True)
        if markdown_path is not None:
            markdown_path.unlink(missing_ok=True)
        raise
    finally:
        connection.execute("SELECT pg_advisory_unlock(hashtext(%s))", (submission_id,))

    return get_submission(connection, submission_id)


def convert_thesis_version_markdown(
    connection: Connection,
    *,
    version_id: str,
) -> SubmissionDetail:
    row = connection.execute(
        """
        SELECT
          id,
          submission_id,
          original_filename,
          file_path,
          file_mime_type
        FROM thesis_versions
        WHERE id = %s
        """,
        (version_id,),
    ).fetchone()
    if row is None:
        raise KeyError(version_id)

    target_path = Path(row["file_path"])
    safe_name = _safe_filename(row["original_filename"])
    markdown_path, markdown_status, markdown_error, markdown_engine, markdown_warnings = _convert_upload_to_markdown(
        target_path=target_path,
        version_id=version_id,
        safe_name=safe_name,
        original_filename=row["original_filename"],
        mime_type=row["file_mime_type"],
    )

    with connection.transaction():
        connection.execute(
            """
            UPDATE thesis_versions
            SET markdown_path = %s,
                markdown_status = %s,
                markdown_engine = %s,
                markdown_warnings = %s::jsonb,
                markdown_error = %s
            WHERE id = %s
            """,
            (
                str(markdown_path) if markdown_status == "converted" else None,
                markdown_status,
                markdown_engine,
                json.dumps(markdown_warnings),
                markdown_error,
                version_id,
            ),
        )
        _insert_audit_event(
            connection,
            actor_user_id=None,
            entity_type="thesis_version",
            entity_id=version_id,
            action="markdown_converted",
            details={
                "submission_id": row["submission_id"],
                "markdown_status": markdown_status,
                "markdown_path": str(markdown_path) if markdown_status == "converted" else None,
                "markdown_engine": markdown_engine,
                "markdown_warnings": markdown_warnings,
                "markdown_error": markdown_error,
            },
        )

    return get_submission(connection, row["submission_id"])


def get_thesis_version_markdown(
    connection: Connection,
    *,
    version_id: str,
) -> str:
    row = connection.execute(
        """
        SELECT markdown_path, markdown_status
        FROM thesis_versions
        WHERE id = %s
        """,
        (version_id,),
    ).fetchone()
    if row is None:
        raise KeyError(version_id)
    if row["markdown_status"] != "converted" or not row["markdown_path"]:
        raise ValueError("Markdown review copy is not available for this thesis version.")

    path = Path(row["markdown_path"])
    return path.read_text(encoding="utf-8")


def _convert_upload_to_markdown(
    *,
    target_path: Path,
    version_id: str,
    safe_name: str,
    original_filename: str,
    mime_type: str | None,
) -> tuple[Path, str, str | None, str | None, list[str]]:
    markdown_path = target_path.parent / f"{version_id}_{Path(safe_name).stem}.md"
    try:
        conversion = convert_to_markdown(
            target_path,
            original_filename=original_filename,
            mime_type=mime_type,
        )
        write_markdown(markdown_path, conversion)
        return markdown_path, "converted", None, conversion.parser_engine, conversion.warnings
    except Exception as exc:
        return markdown_path, "failed", f"{exc.__class__.__name__}: {exc}", None, []
