from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    business_description: str = ""
    target_locations: list[str] = []
    services: list[str] = []
    competitors: list[str] = []


class Project(ProjectCreate):
    id: int
    created_at: str
    updated_at: str
