"""
Analyzer Agent - Analyzes .NET projects and extracts comprehensive information.
"""

import os
import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List
from pathlib import Path

from .base_agent import BaseAgent
from models.project import (
    ProjectInfo, ProjectAnalysis, ControllerInfo, 
    ServiceInfo, ModelInfo, DependencyInfo, EndpointInfo
)
from services.llm_service import PROMPT_TEMPLATES


class AnalyzerAgent(BaseAgent):
    """
    Agent responsible for analyzing .NET projects.
    
    Extracts:
    - Project structure and type
    - Controllers and endpoints
    - Services and their dependencies
    - Models/DTOs
    - NuGet dependencies
    - Configuration files
    """
    
    def __init__(self, llm_service):
        super().__init__(llm_service, "AnalyzerAgent")
    
    async def run(self, project_path: str) -> Dict[str, Any]:
        """
        Analyze a .NET project.
        
        Args:
            project_path: Path to the .NET project directory
            
        Returns:
            Complete project analysis
        """
        return await self.analyze(project_path)
    
    async def analyze(self, project_path: str) -> ProjectAnalysis:
        """
        Perform comprehensive analysis of a .NET project.
        
        Args:
            project_path: Path to the .NET project directory
            
        Returns:
            ProjectAnalysis object with all extracted information
        """
        self.update_progress(0.0, "Starting project analysis")
        
        project_path = Path(project_path)
        if not project_path.exists():
            raise ValueError(f"Project path does not exist: {project_path}")
        
        # Step 1: Find and parse project file
        self.update_progress(0.1, "Parsing project file")
        project_info = await self._parse_project_file(project_path)
        
        # Step 2: Scan file structure
        self.update_progress(0.2, "Scanning file structure")
        file_structure = self._scan_file_structure(project_path)
        
        # Step 3: Find all C# files
        cs_files = self._find_cs_files(project_path)
        self.log_info(f"Found {len(cs_files)} C# files")
        
        # Step 4: Analyze controllers
        self.update_progress(0.3, "Analyzing controllers")
        controllers = await self._analyze_controllers(project_path, cs_files)
        
        # Step 5: Analyze services
        self.update_progress(0.5, "Analyzing services")
        services = await self._analyze_services(project_path, cs_files)
        
        # Step 6: Analyze models
        self.update_progress(0.6, "Analyzing models")
        models = await self._analyze_models(project_path, cs_files)
        
        # Step 7: Parse dependencies
        self.update_progress(0.7, "Parsing dependencies")
        dependencies = await self._parse_dependencies(project_path)
        
        # Step 8: Find configuration files
        self.update_progress(0.8, "Finding configuration files")
        config_files = self._find_config_files(project_path)
        
        # Step 9: Detect patterns and challenges
        self.update_progress(0.9, "Detecting patterns and challenges")
        patterns, challenges = await self._detect_patterns_and_challenges(
            project_path, controllers, services, models, dependencies
        )
        
        # Step 10: Build final analysis
        self.update_progress(1.0, "Analysis complete")
        
        analysis = ProjectAnalysis(
            project=project_info,
            controllers=controllers,
            services=services,
            models=models,
            dependencies=dependencies,
            configuration_files=config_files,
            entry_point=self._find_entry_point(project_path),
            patterns_detected=patterns,
            migration_challenges=challenges,
            file_structure=file_structure
        )
        
        return analysis
    
    async def _parse_project_file(self, project_path: Path) -> ProjectInfo:
        """Parse .csproj file to extract project information."""
        csproj_files = list(project_path.glob("*.csproj"))
        
        if not csproj_files:
            # Check subdirectories
            csproj_files = list(project_path.glob("**/*.csproj"))
        
        if not csproj_files:
            raise ValueError("No .csproj file found in project directory")
        
        csproj_file = csproj_files[0]
        self.log_info(f"Parsing project file: {csproj_file}")
        
        try:
            tree = ET.parse(csproj_file)
            root = tree.getroot()
            
            # Extract target framework
            target_framework = "unknown"
            tf_elem = root.find(".//TargetFramework")
            if tf_elem is not None and tf_elem.text:
                target_framework = tf_elem.text
            
            # Extract SDK
            sdk = root.get("Sdk", "Microsoft.NET.Sdk")
            
            # Determine project type
            project_type = "Library"
            if "Web" in sdk:
                project_type = "WebAPI"
            elif "Worker" in sdk:
                project_type = "Worker"
            
            # Check for web-related packages
            for pkg_ref in root.findall(".//PackageReference"):
                pkg_name = pkg_ref.get("Include", "")
                if "AspNetCore" in pkg_name:
                    project_type = "WebAPI"
                    break
            
            return ProjectInfo(
                name=csproj_file.stem,
                path=str(project_path),
                project_type=project_type,
                target_framework=target_framework,
                sdk=sdk
            )
            
        except ET.ParseError as e:
            self.log_error(f"Failed to parse .csproj: {e}")
            return ProjectInfo(
                name=csproj_file.stem,
                path=str(project_path),
                project_type="Unknown",
                target_framework="unknown"
            )
    
    def _scan_file_structure(self, project_path: Path) -> Dict[str, Any]:
        """Scan and return the file structure as a dictionary."""
        structure = {}
        
        for item in project_path.iterdir():
            if item.name.startswith('.') or item.name in ['bin', 'obj', 'node_modules']:
                continue
            
            if item.is_dir():
                structure[item.name] = self._scan_file_structure(item)
            else:
                structure[item.name] = "file"
        
        return structure
    
    def _find_cs_files(self, project_path: Path) -> List[Path]:
        """Find all C# files in the project."""
        cs_files = []
        
        for cs_file in project_path.glob("**/*.cs"):
            # Skip bin/obj directories
            if 'bin' in cs_file.parts or 'obj' in cs_file.parts:
                continue
            cs_files.append(cs_file)
        
        return cs_files
    
    async def _analyze_controllers(
        self, 
        project_path: Path, 
        cs_files: List[Path]
    ) -> List[ControllerInfo]:
        """Analyze controller files."""
        controllers = []
        
        # Find files that look like controllers
        controller_files = [
            f for f in cs_files 
            if 'controller' in f.name.lower() or 'controllers' in str(f).lower()
        ]
        
        for file_path in controller_files:
            try:
                content = file_path.read_text(encoding='utf-8')
                
                # Extract class name
                class_match = re.search(r'class\s+(\w+)\s*:', content)
                if not class_match:
                    continue
                
                class_name = class_match.group(1)
                
                # Extract route prefix
                route_match = re.search(r'\[Route\("([^"]+)"\)\]', content)
                route_prefix = route_match.group(1) if route_match else None
                
                # Extract endpoints
                endpoints = self._extract_endpoints(content, class_name, route_prefix)
                
                # Extract dependencies (constructor injection)
                dependencies = self._extract_dependencies(content, class_name)
                
                controllers.append(ControllerInfo(
                    name=class_name,
                    file_path=str(file_path.relative_to(project_path)),
                    route_prefix=route_prefix,
                    endpoints=endpoints,
                    dependencies=dependencies
                ))
                
            except Exception as e:
                self.log_error(f"Error analyzing controller {file_path}: {e}")
        
        return controllers
    
    def _extract_endpoints(
        self, 
        content: str, 
        controller_name: str,
        route_prefix: str = None
    ) -> List[EndpointInfo]:
        """Extract endpoints from controller content."""
        endpoints = []
        
        # Patterns for HTTP method attributes
        http_patterns = [
            (r'\[HttpGet(?:\("([^"]*)"\))?\]', 'GET'),
            (r'\[HttpPost(?:\("([^"]*)"\))?\]', 'POST'),
            (r'\[HttpPut(?:\("([^"]*)"\))?\]', 'PUT'),
            (r'\[HttpDelete(?:\("([^"]*)"\))?\]', 'DELETE'),
            (r'\[HttpPatch(?:\("([^"]*)"\))?\]', 'PATCH'),
        ]
        
        # Find method declarations with HTTP attributes
        for pattern, http_method in http_patterns:
            for match in re.finditer(pattern, content):
                route = match.group(1) if match.group(1) else ""
                
                # Find the method name after the attribute
                remaining = content[match.end():]
                method_match = re.search(
                    r'public\s+(?:async\s+)?(?:Task<)?(\w+)>?\s+(\w+)\s*\(([^)]*)\)',
                    remaining[:500]  # Look within next 500 chars
                )
                
                if method_match:
                    return_type = method_match.group(1)
                    method_name = method_match.group(2)
                    params_str = method_match.group(3)
                    
                    # Parse parameters
                    parameters = []
                    if params_str.strip():
                        for param in params_str.split(','):
                            param = param.strip()
                            parts = param.split()
                            if len(parts) >= 2:
                                parameters.append({
                                    'type': parts[-2],
                                    'name': parts[-1]
                                })
                    
                    # Build full route
                    full_route = route_prefix or ""
                    if route:
                        if full_route and not full_route.endswith('/'):
                            full_route += '/'
                        full_route += route
                    
                    endpoints.append(EndpointInfo(
                        http_method=http_method,
                        route=full_route or f"/{controller_name.replace('Controller', '').lower()}",
                        controller=controller_name,
                        method_name=method_name,
                        parameters=parameters,
                        return_type=return_type
                    ))
        
        return endpoints
    
    def _extract_dependencies(self, content: str, class_name: str) -> List[str]:
        """Extract injected dependencies from constructor."""
        dependencies = []
        
        # Find constructor
        ctor_pattern = rf'public\s+{class_name}\s*\(([^)]+)\)'
        ctor_match = re.search(ctor_pattern, content)
        
        if ctor_match:
            params = ctor_match.group(1)
            # Extract types from parameters
            for param in params.split(','):
                param = param.strip()
                if param:
                    # Get the type (first word)
                    type_match = re.match(r'(\w+)', param)
                    if type_match:
                        dependencies.append(type_match.group(1))
        
        return dependencies
    
    async def _analyze_services(
        self, 
        project_path: Path, 
        cs_files: List[Path]
    ) -> List[ServiceInfo]:
        """Analyze service files."""
        services = []
        
        # Find files that look like services
        service_files = [
            f for f in cs_files 
            if 'service' in f.name.lower() and 
               not f.name.startswith('I')  # Skip interfaces
        ]
        
        for file_path in service_files:
            try:
                content = file_path.read_text(encoding='utf-8')
                
                # Extract class name
                class_match = re.search(r'class\s+(\w+)', content)
                if not class_match:
                    continue
                
                class_name = class_match.group(1)
                
                # Find interface
                interface_match = re.search(rf'class\s+{class_name}\s*:\s*(\w+)', content)
                interface_name = interface_match.group(1) if interface_match else None
                
                # Extract method names
                methods = re.findall(r'public\s+(?:async\s+)?(?:\w+<[\w,\s]+>|\w+)\s+(\w+)\s*\(', content)
                
                # Extract dependencies
                dependencies = self._extract_dependencies(content, class_name)
                
                services.append(ServiceInfo(
                    name=class_name,
                    interface_name=interface_name,
                    file_path=str(file_path.relative_to(project_path)),
                    methods=methods,
                    dependencies=dependencies
                ))
                
            except Exception as e:
                self.log_error(f"Error analyzing service {file_path}: {e}")
        
        return services
    
    async def _analyze_models(
        self, 
        project_path: Path, 
        cs_files: List[Path]
    ) -> List[ModelInfo]:
        """Analyze model/DTO files."""
        models = []
        
        # Find files that look like models
        model_files = [
            f for f in cs_files 
            if any(x in f.name.lower() for x in ['model', 'dto', 'entity', 'request', 'response'])
            or 'models' in str(f).lower()
            or 'entities' in str(f).lower()
        ]
        
        for file_path in model_files:
            try:
                content = file_path.read_text(encoding='utf-8')
                
                # Find all classes in file
                for class_match in re.finditer(r'class\s+(\w+)', content):
                    class_name = class_match.group(1)
                    
                    # Check if it's an entity (has EF attributes)
                    is_entity = '[Table(' in content or '[Key]' in content
                    
                    # Extract properties
                    props = []
                    prop_pattern = r'public\s+([\w<>\[\],\s\?]+)\s+(\w+)\s*\{\s*get;'
                    for prop_match in re.finditer(prop_pattern, content):
                        props.append({
                            'type': prop_match.group(1).strip(),
                            'name': prop_match.group(2)
                        })
                    
                    models.append(ModelInfo(
                        name=class_name,
                        file_path=str(file_path.relative_to(project_path)),
                        properties=props,
                        is_entity=is_entity
                    ))
                    
            except Exception as e:
                self.log_error(f"Error analyzing model {file_path}: {e}")
        
        return models
    
    async def _parse_dependencies(self, project_path: Path) -> List[DependencyInfo]:
        """Parse NuGet dependencies from .csproj."""
        dependencies = []
        
        csproj_files = list(project_path.glob("**/*.csproj"))
        if not csproj_files:
            return dependencies
        
        # Common NuGet → Maven mappings
        package_mappings = {
            'Microsoft.AspNetCore': 'org.springframework.boot:spring-boot-starter-web',
            'Microsoft.EntityFrameworkCore': 'org.springframework.boot:spring-boot-starter-data-jpa',
            'Newtonsoft.Json': 'com.fasterxml.jackson.core:jackson-databind',
            'Swashbuckle.AspNetCore': 'org.springdoc:springdoc-openapi-starter-webmvc-ui',
            'Serilog': 'ch.qos.logback:logback-classic',
            'AutoMapper': 'org.mapstruct:mapstruct',
        }
        
        for csproj_file in csproj_files:
            try:
                tree = ET.parse(csproj_file)
                root = tree.getroot()
                
                for pkg_ref in root.findall(".//PackageReference"):
                    pkg_name = pkg_ref.get("Include", "")
                    pkg_version = pkg_ref.get("Version", "")
                    
                    # Find Maven equivalent
                    maven_equiv = None
                    for nuget_pattern, maven_artifact in package_mappings.items():
                        if nuget_pattern in pkg_name:
                            maven_equiv = maven_artifact
                            break
                    
                    dependencies.append(DependencyInfo(
                        name=pkg_name,
                        version=pkg_version,
                        maven_equivalent=maven_equiv
                    ))
                    
            except Exception as e:
                self.log_error(f"Error parsing dependencies from {csproj_file}: {e}")
        
        return dependencies
    
    def _find_config_files(self, project_path: Path) -> List[str]:
        """Find configuration files."""
        config_patterns = [
            'appsettings*.json',
            'launchSettings.json',
            'web.config',
            'app.config',
        ]
        
        config_files = []
        for pattern in config_patterns:
            for config_file in project_path.glob(f"**/{pattern}"):
                if 'bin' not in config_file.parts and 'obj' not in config_file.parts:
                    config_files.append(str(config_file.relative_to(project_path)))
        
        return config_files
    
    def _find_entry_point(self, project_path: Path) -> str:
        """Find the main entry point file."""
        for name in ['Program.cs', 'Startup.cs']:
            matches = list(project_path.glob(f"**/{name}"))
            if matches:
                return str(matches[0].relative_to(project_path))
        return None
    
    async def _detect_patterns_and_challenges(
        self,
        project_path: Path,
        controllers: List[ControllerInfo],
        services: List[ServiceInfo],
        models: List[ModelInfo],
        dependencies: List[DependencyInfo]
    ) -> tuple[List[str], List[str]]:
        """Detect architectural patterns and migration challenges."""
        patterns = []
        challenges = []
        
        # Detect patterns
        if any('Repository' in s.name for s in services):
            patterns.append("Repository Pattern")
        
        if any(s.interface_name for s in services):
            patterns.append("Dependency Injection")
        
        if any(m.is_entity for m in models):
            patterns.append("Entity Framework")
            challenges.append("Database migration required (EF Core → JPA)")
        
        dep_names = [d.name.lower() for d in dependencies]
        
        if any('mediatr' in d for d in dep_names):
            patterns.append("CQRS/Mediator Pattern")
            challenges.append("MediatR not available in Java, consider Spring ApplicationEvent")
        
        if any('automapper' in d for d in dep_names):
            patterns.append("AutoMapper")
            challenges.append("AutoMapper → MapStruct migration")
        
        if any('signalr' in d for d in dep_names):
            patterns.append("SignalR (Real-time)")
            challenges.append("SignalR → Spring WebSocket migration")
        
        # Check for async patterns
        for cs_file in project_path.glob("**/*.cs"):
            if 'bin' in cs_file.parts or 'obj' in cs_file.parts:
                continue
            try:
                content = cs_file.read_text(encoding='utf-8')
                if 'async Task' in content:
                    patterns.append("Async/Await Pattern")
                    break
            except:
                pass
        
        return list(set(patterns)), list(set(challenges))
