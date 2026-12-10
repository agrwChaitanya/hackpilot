from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class Brief(BaseModel):
    theme: str = Field(..., description="The hackathon theme or challenge description")
    rules: list[str] = Field(default_factory=list, description="Rules or constraints for the hackathon")
    criteria: list[str] = Field(..., min_length=1, description="Evaluation criteria for judging")
    hours: int = Field(..., gt=0, description="Time limit in hours")


class ProjectContract(BaseModel):
    summary: str = Field(..., description="High-level summary of the generated application specification")
    architecture: str = Field(default="FastAPI backend and React frontend", description="Frontend and backend architecture details")
    api_schemas: dict[str, Any] = Field(default_factory=dict, description="OpenAPI specification dictionary for backend API")
    conventions: list[str] = Field(default_factory=list, description="Coding style, typing rules, naming conventions")
    dependencies: list[str] = Field(default_factory=list, description="Required npm/pip packages")
    features: list[str] = Field(..., min_length=1, description="List of core features to implement")
    openapi: dict[str, Any] = Field(default_factory=dict, description="Backward compatibility openapi dict")


Spec = ProjectContract


class Task(BaseModel):
    id: str = Field(..., description="Unique identifier for the task")
    role: Literal["frontend", "backend"] = Field(..., description="Assigned role for the LLM executing this task")
    goal: str = Field(..., description="Specific goal or objective of the task")
    files: list[str] = Field(default_factory=list, description="Files to be created or modified")
    dependencies: list[str] = Field(default_factory=list, description="Task IDs this task depends on")
    status: Literal["todo", "done", "failed"] = Field(default="todo", description="Current execution status of the task")
    error: Optional[str] = Field(default=None, description="Error message if the task failed")
