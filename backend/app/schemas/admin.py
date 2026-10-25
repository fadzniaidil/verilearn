from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class AIProviderSettingsUpdate(BaseModel):
    # Two local CLIs, each driven as a subprocess through its own signed-in
    # session. Still no API key: the HTTP providers removed in migration 029
    # stay removed.
    provider: Literal["claude_cli", "codex_cli"] = "claude_cli"
    # Blank is allowed and meaningful for Codex: it then uses the model in
    # `~/.codex/config.toml`, which is by definition one the account can use.
    # Claude Code has no equivalent, so a blank there falls back to the
    # configured default.
    model: str = Field(default="", max_length=120)
    enabled: bool


class AIProviderSettingsDetail(BaseModel):
    provider: str
    model: str
    # The model remembered per provider, so the screen can restore the right one
    # when the administrator switches back rather than carrying the other CLI's
    # model name across.
    models: dict[str, str] = Field(default_factory=dict)
    enabled: bool
    updated_at: datetime


class AIProviderTestResult(BaseModel):
    success: bool
    provider: str
    model: str
    message: str


class StudentSupervisorAssignmentCreate(BaseModel):
    student_username: str = Field(min_length=1, max_length=120)
    supervisor_username: str = Field(min_length=1, max_length=120)
    assigned_by_username: str | None = Field(default=None, max_length=120)
    # 'main' holds academic authority: the decision route authorizes against it,
    # and a student may have exactly one active main supervisor. 'co' advises -
    # same evidence, comments only.
    #
    # Omitted means "whichever fits": main if the student has none yet, co
    # otherwise. That makes the first assignment do the obvious thing while
    # guaranteeing a later one can never silently displace the sitting main
    # supervisor - moving academic authority has to be asked for by name.
    role: Literal["main", "co"] | None = None


class StudentSupervisorAssignmentDetail(BaseModel):
    id: str
    student_id: str
    student_username: str
    student_name: str
    supervisor_id: str
    supervisor_username: str
    supervisor_name: str
    role: str
    assigned_by_user_id: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StudentSupervisorAssignmentUpdate(BaseModel):
    """Change one assignment: its role, whether it is still active, or both.

    Both fields are optional, and an omitted field is left alone - PATCH
    semantics, so an admin changing a role cannot accidentally reactivate a
    retired assignment by sending a stale record back.
    """

    role: Literal["main", "co"] | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_a_change(self) -> "StudentSupervisorAssignmentUpdate":
        if self.role is None and self.is_active is None:
            raise ValueError("Specify role, is_active, or both.")
        return self


class StudentSupervisorAssignmentList(BaseModel):
    student_id: str
    student_username: str
    assignments: list[StudentSupervisorAssignmentDetail]
