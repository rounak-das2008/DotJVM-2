"""
Pydantic models for migration state and progress.
"""

from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from enum import Enum
from datetime import datetime


class MigrationPhase(str, Enum):
    """Phases of the migration process."""
    PENDING = "pending"
    ANALYZING = "analyzing"
    PLANNING = "planning"
    MIGRATING = "migrating"
    VALIDATING = "validating"
    FIXING = "fixing"
    COMPLETED = "completed"
    FAILED = "failed"


class AgentStatus(str, Enum):
    """Status of an individual agent."""
    IDLE = "idle"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    WAITING = "waiting"


class AgentState(BaseModel):
    """State of an individual agent."""
    name: str
    status: AgentStatus = AgentStatus.IDLE
    progress: float = 0.0
    current_task: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class FileMapping(BaseModel):
    """Mapping of source .NET file to target Java file."""
    source_path: str
    target_path: str
    status: str = "pending"  # pending, migrated, error
    error: Optional[str] = None


class ValidationError(BaseModel):
    """A validation error found during build/test."""
    file: str
    line: Optional[int] = None
    column: Optional[int] = None
    error_code: Optional[str] = None
    message: str
    severity: str = "error"  # error, warning


class FixAttempt(BaseModel):
    """Record of an attempted fix."""
    error: ValidationError
    fix_description: str
    code_change: str
    success: bool
    timestamp: datetime = None
    
    def __init__(self, **data):
        if 'timestamp' not in data or data['timestamp'] is None:
            data['timestamp'] = datetime.now()
        super().__init__(**data)


class MigrationState(BaseModel):
    """Complete state of a migration job."""
    job_id: str
    source_path: str
    output_path: str
    phase: MigrationPhase = MigrationPhase.PENDING
    
    # Agent states
    analyzer_state: AgentState = None
    architect_state: AgentState = None
    migrator_state: AgentState = None
    validator_state: AgentState = None
    
    # Progress tracking
    overall_progress: float = 0.0
    file_mappings: List[FileMapping] = []
    validation_errors: List[ValidationError] = []
    fix_attempts: List[FixAttempt] = []
    
    # Results
    analysis_result: Optional[Dict[str, Any]] = None
    migration_plan: Optional[Dict[str, Any]] = None
    
    # Timestamps
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # Logs
    logs: List[str] = []
    
    def __init__(self, **data):
        super().__init__(**data)
        if not self.analyzer_state:
            self.analyzer_state = AgentState(name="Analyzer")
        if not self.architect_state:
            self.architect_state = AgentState(name="Architect")
        if not self.migrator_state:
            self.migrator_state = AgentState(name="Migrator")
        if not self.validator_state:
            self.validator_state = AgentState(name="Validator")
    
    def add_log(self, message: str):
        """Add a log message with timestamp."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.logs.append(f"[{timestamp}] {message}")
    
    def calculate_progress(self) -> float:
        """Calculate overall progress based on phase and agent states."""
        phase_weights = {
            MigrationPhase.PENDING: 0.0,
            MigrationPhase.ANALYZING: 0.1,
            MigrationPhase.PLANNING: 0.25,
            MigrationPhase.MIGRATING: 0.6,
            MigrationPhase.VALIDATING: 0.85,
            MigrationPhase.FIXING: 0.9,
            MigrationPhase.COMPLETED: 1.0,
            MigrationPhase.FAILED: self.overall_progress,
        }
        
        base_progress = phase_weights.get(self.phase, 0.0)
        
        # Add agent progress within phase
        if self.phase == MigrationPhase.ANALYZING:
            base_progress += self.analyzer_state.progress * 0.15
        elif self.phase == MigrationPhase.PLANNING:
            base_progress += self.architect_state.progress * 0.35
        elif self.phase == MigrationPhase.MIGRATING:
            base_progress += self.migrator_state.progress * 0.25
        elif self.phase == MigrationPhase.VALIDATING:
            base_progress += self.validator_state.progress * 0.1
        
        self.overall_progress = min(base_progress, 1.0)
        return self.overall_progress


class MigrationPlan(BaseModel):
    """The migration plan created by the Architect Agent."""
    java_project_name: str
    java_package_base: str  # e.g., com.example.myapp
    spring_boot_version: str = "3.2.0"
    java_version: str = "17"
    
    # Dependency mappings
    maven_dependencies: List[Dict[str, str]] = []  # groupId, artifactId, version
    
    # Structure
    source_directory: str = "src/main/java"
    resources_directory: str = "src/main/resources"
    test_directory: str = "src/test/java"
    
    # Migration phases
    phases: List[Dict[str, Any]] = []  # Ordered list of migration steps
    
    # File mappings
    file_plan: List[Dict[str, str]] = []  # source -> target path mappings
