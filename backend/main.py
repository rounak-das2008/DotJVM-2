"""
Main FastAPI application for the .NET to Java Migrator Agent.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import asyncio
import json

from config import CORS_ORIGINS, API_HOST, API_PORT
from agents.analyzer_agent import AnalyzerAgent
from agents.architect_agent import ArchitectAgent
from agents.migrator_agent import MigratorAgent
from agents.validator_agent import ValidatorAgent
from agents.assistant_agent import AssistantAgent
from services.llm_service import LLMService
from services.knowledge_base import KnowledgeBase

app = FastAPI(
    title=".NET to Java Migrator Agent",
    description="AI-powered migration tool for converting .NET projects to Java",
    version="0.1.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
llm_service = LLMService()
knowledge_base = KnowledgeBase()

# Store active WebSocket connections for log streaming
active_connections: List[WebSocket] = []


class MigrationRequest(BaseModel):
    """Request model for starting a migration."""
    dotnet_project_path: str
    output_path: Optional[str] = None


class ChatRequest(BaseModel):
    """Request model for chat/assistant interactions."""
    message: str
    context_path: Optional[str] = None


class MigrationStatus(BaseModel):
    """Response model for migration status."""
    status: str
    current_phase: str
    progress: float
    logs: List[str]


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "healthy", "service": ".NET to Java Migrator Agent"}


@app.get("/api/health")
async def health_check():
    """Detailed health check."""
    return {
        "status": "healthy",
        "llm_service": llm_service.is_initialized(),
        "knowledge_base_entries": knowledge_base.get_pattern_count()
    }


@app.post("/api/migrate")
async def start_migration(request: MigrationRequest):
    """
    Start the migration process for a .NET project.
    This triggers the multi-agent pipeline and runs it synchronously.
    """
    try:
        import os
        from pathlib import Path
        from config import OUTPUT_DIR
        
        # Validate project path exists
        if not os.path.exists(request.dotnet_project_path):
            raise HTTPException(
                status_code=400,
                detail=f"Project path does not exist: {request.dotnet_project_path}"
            )
        
        # Determine output path
        if request.output_path:
            output_path = Path(request.output_path)
        else:
            project_name = Path(request.dotnet_project_path).name.lower().replace('.', '-')
            output_path = OUTPUT_DIR / project_name
        
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize agents
        analyzer = AnalyzerAgent(llm_service)
        architect = ArchitectAgent(llm_service)
        migrator = MigratorAgent(llm_service)
        validator = ValidatorAgent(llm_service, knowledge_base)
        
        job_id = f"migration_{id(request)}"
        
        # Phase 1: Analyze
        analysis = await analyzer.analyze(request.dotnet_project_path)
        
        # Phase 2: Create migration plan
        plan = await architect.create_plan(analysis)
        
        # Phase 3: Execute migration
        migration_result = await migrator.migrate(
            analysis=analysis,
            plan=plan,
            output_path=str(output_path)
        )
        
        # Phase 4: Validate and fix (optional - can be slow)
        validation_result = None
        if migration_result.get("status") in ["completed", "completed_with_errors"]:
            try:
                validation_result = await validator.validate_and_fix(
                    str(output_path),
                    max_iterations=5
                )
            except Exception as val_error:
                validation_result = {"status": "skipped", "error": str(val_error)}
        
        return {
            "job_id": job_id,
            "status": "completed",
            "output_path": str(output_path),
            "analysis": {
                "project_name": analysis.project.name,
                "project_type": analysis.project.project_type,
                "controllers": len(analysis.controllers),
                "services": len(analysis.services),
                "models": len(analysis.models)
            },
            "migration": migration_result,
            "validation": validation_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze")
async def analyze_project(request: MigrationRequest):
    """
    Analyze a .NET project without starting full migration.
    Returns project structure and analysis report.
    """
    try:
        import os
        if not os.path.exists(request.dotnet_project_path):
            raise HTTPException(
                status_code=400,
                detail=f"Project path does not exist: {request.dotnet_project_path}"
            )
        
        analyzer = AnalyzerAgent(llm_service)
        analysis = await analyzer.analyze(request.dotnet_project_path)
        
        return {
            "status": "success",
            "analysis": analysis
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat")
async def chat(request: ChatRequest):
    """
    Chat endpoint for the Assistant Agent.
    Handles post-migration queries and modification requests.
    """
    try:
        assistant = AssistantAgent(llm_service)
        response = await assistant.chat(
            message=request.message,
            context_path=request.context_path
        )
        
        return {
            "status": "success",
            "response": response
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/patterns")
async def get_patterns():
    """
    Get all learned patterns from the knowledge base.
    """
    return {
        "status": "success",
        "patterns": knowledge_base.get_all_patterns()
    }


@app.websocket("/ws/logs")
async def websocket_logs(websocket: WebSocket):
    """
    WebSocket endpoint for real-time log streaming during migration.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and listen for any messages
            data = await websocket.receive_text()
            # Echo back for now (can be used for commands)
            await websocket.send_json({"type": "ack", "data": data})
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT)
