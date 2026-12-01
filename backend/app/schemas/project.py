from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.schemas.common import UserBrief


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: str = Field(default="", max_length=2000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Project name must be at least 2 characters long")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return value.strip()


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    description: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Project name must be at least 2 characters long")
        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return value.strip()


class ProjectMemberAdd(BaseModel):
    user_id: Optional[int] = Field(default=None, gt=0)
    email: Optional[EmailStr] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: Optional[EmailStr]) -> Optional[str]:
        if value is None:
            return None
        return str(value).strip().lower()

    @model_validator(mode="after")
    def ensure_identifier_present(self) -> "ProjectMemberAdd":
        if self.user_id is None and self.email is None:
            raise ValueError("Either user_id or email must be provided")
        return self


class ProjectMemberResponse(BaseModel):
    id: int
    project_id: int
    user_id: int
    joined_at: datetime
    user: UserBrief

    model_config = {"from_attributes": True}


class ProjectSummaryResponse(BaseModel):
    id: int
    name: str
    description: str
    owner_id: int
    owner: UserBrief
    member_count: int
    task_count: int
    completed_task_count: int
    created_at: datetime
    updated_at: datetime


class ProjectDetailResponse(ProjectSummaryResponse):
    members: List[ProjectMemberResponse]
