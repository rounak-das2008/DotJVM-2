"""
Pydantic models for .NET project analysis.
"""

from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class EndpointInfo(BaseModel):
    """Information about an API endpoint."""
    http_method: str  # GET, POST, PUT, DELETE, etc.
    route: str
    controller: str
    method_name: str
    parameters: List[Dict[str, str]] = []
    return_type: Optional[str] = None


class ControllerInfo(BaseModel):
    """Information about a controller class."""
    name: str
    file_path: str
    route_prefix: Optional[str] = None
    endpoints: List[EndpointInfo] = []
    dependencies: List[str] = []  # Injected services


class ServiceInfo(BaseModel):
    """Information about a service class."""
    name: str
    interface_name: Optional[str] = None
    file_path: str
    methods: List[str] = []
    dependencies: List[str] = []


class ModelInfo(BaseModel):
    """Information about a model/DTO class."""
    name: str
    file_path: str
    properties: List[Dict[str, str]] = []  # name -> type mapping
    is_entity: bool = False  # True if it's an EF entity


class DependencyInfo(BaseModel):
    """Information about a NuGet package dependency."""
    name: str
    version: str
    maven_equivalent: Optional[str] = None  # Suggested Maven artifact


class ProjectInfo(BaseModel):
    """Complete .NET project information."""
    name: str
    path: str
    project_type: str  # WebAPI, MVC, Console, Library
    target_framework: str  # net6.0, net7.0, net8.0, etc.
    sdk: Optional[str] = None


class ProjectAnalysis(BaseModel):
    """Complete analysis of a .NET project."""
    project: ProjectInfo
    controllers: List[ControllerInfo] = []
    services: List[ServiceInfo] = []
    models: List[ModelInfo] = []
    dependencies: List[DependencyInfo] = []
    configuration_files: List[str] = []
    entry_point: Optional[str] = None  # Program.cs or Startup.cs
    patterns_detected: List[str] = []  # Repository, UnitOfWork, etc.
    migration_challenges: List[str] = []  # Potential issues
    file_structure: Dict[str, Any] = {}  # Directory tree
