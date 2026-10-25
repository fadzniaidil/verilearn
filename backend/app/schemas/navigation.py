from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class NavigationItemBase(BaseModel):
    label: str = Field(min_length=1, max_length=80)
    route: str = Field(pattern=r"^/[a-z0-9][a-z0-9/-]*$", max_length=120)
    page_key: str = Field(pattern=r"^[a-z][a-z0-9_-]*$", max_length=80)
    icon: str = Field(default="circle", min_length=1, max_length=40)
    permission: str | None = Field(default=None, max_length=120)
    allowed_roles: list[str] = Field(min_length=1)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True

    @field_validator("page_key")
    @classmethod
    def validate_page_key(cls, page_key: str) -> str:
        implemented = {
            "dashboard", "student", "supervisor", "admin",
            "menu-management", "examiner", "coordinator", "research-papers", "second-brain",
        }
        if page_key not in implemented:
            raise ValueError("Page key does not map to an implemented frontend page")
        return page_key

    @field_validator("allowed_roles")
    @classmethod
    def validate_roles(cls, roles: list[str]) -> list[str]:
        valid = {"student", "supervisor", "admin", "examiner", "programme_coordinator"}
        if not set(roles).issubset(valid):
            raise ValueError("One or more roles are invalid")
        return list(dict.fromkeys(roles))


class NavigationItemCreate(NavigationItemBase):
    pass


class NavigationItemUpdate(NavigationItemBase):
    pass


class NavigationItemDetail(NavigationItemBase):
    id: str
    created_at: datetime
    updated_at: datetime
