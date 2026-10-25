from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.email import rewrite_demo_email


class SubmissionCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    student_name: str = Field(min_length=1, max_length=160)
    student_email: EmailStr
    programme: str | None = Field(default=None, max_length=160)
    supervisor_name: str | None = Field(default=None, max_length=160)
    supervisor_email: EmailStr | None = None

    @field_validator("student_email", "supervisor_email", mode="before")
    @classmethod
    def rewrite_reserved_demo_domains(cls, value: object) -> object:
        return rewrite_demo_email(value)


class ThesisVersion(BaseModel):
    id: str
    version_number: int
    original_filename: str
    file_mime_type: str | None
    file_size_bytes: int | None
    upload_status: str
    markdown_path: str | None
    markdown_status: str
    markdown_engine: str | None
    markdown_warnings: list[str]
    markdown_error: str | None
    # The Claude hallucination check on this draft. Five states, because
    # "nobody has checked this" and "the check found nothing" must never read
    # the same on screen:
    #   not_started - uploaded before automatic checking existed
    #   queued      - upload accepted, the check has not begun
    #   running     - the model is being called
    #   complete    - the check finished (read `verification_error` for stages
    #                 that could not run within it)
    #   failed      - the check could not complete; the draft is unverified and
    #                 was routed to supervisor review
    verification_state: str
    verification_started_at: datetime | None
    verification_finished_at: datetime | None
    # Non-null on `failed`, and on `complete` when some stage inside the run did
    # not execute. Plain language: a student reads this.
    verification_error: str | None
    uploaded_at: datetime


class SubmissionDetail(BaseModel):
    id: str
    student_id: str
    title: str
    programme: str | None
    status: str
    current_version_id: str | None
    student_name: str
    student_email: str
    supervisor_id: str | None
    supervisor_name: str | None
    supervisor_email: str | None
    created_at: datetime
    updated_at: datetime
    versions: list[ThesisVersion]


class SubmissionList(BaseModel):
    items: list[SubmissionDetail]
