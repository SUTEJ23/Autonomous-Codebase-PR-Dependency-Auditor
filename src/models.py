from dataclasses import dataclass, field
from typing import List, Set
from pydantic import BaseModel, Field


@dataclass
class CodeNode:
    """Represents a single source file in the dependency graph."""
    file_path: str          # Relative path e.g. 'backend/models/User.js'
    module_name: str        # Module identifier e.g. 'backend/models/User'
    functions: List[str] = field(default_factory=list)
    classes: List[str] = field(default_factory=list)
    imports: Set[str] = field(default_factory=set)
    content: str = ""


class BreakingChangeItem(BaseModel):
    affected_file: str = Field(description="Path of the dependent file that might break")
    reason: str = Field(description="Clear explanation of why this file breaks or is affected")
    severity: str = Field(description="High, Medium, or Low")
    suggested_fix: str = Field(description="Code snippet or concrete fix recommendation")


class AuditReport(BaseModel):
    risk_score: int = Field(description="Overall risk score from 1 (safe) to 10 (critical)")
    summary: str = Field(description="Executive summary of the change impact")
    breaking_changes: List[BreakingChangeItem] = Field(
        default_factory=list,
        description="List of specific breaking changes or logic risks in dependent files",
    )
    security_warnings: List[str] = Field(
        default_factory=list,
        description="Any security issues found in the modified code",
    )
