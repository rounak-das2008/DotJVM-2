"""
Architect Agent - Creates migration plans from .NET to Java/Spring Boot.
"""

from typing import Any, Dict, List
from pathlib import Path

from .base_agent import BaseAgent
from models.project import ProjectAnalysis, DependencyInfo
from models.migration import MigrationPlan


class ArchitectAgent(BaseAgent):
    """
    Agent responsible for creating migration plans.
    
    Takes the analysis from AnalyzerAgent and creates:
    - Java project structure
    - Maven dependencies
    - Package naming
    - Migration sequence
    """
    
    def __init__(self, llm_service):
        super().__init__(llm_service, "ArchitectAgent")
    
    async def run(self, analysis: ProjectAnalysis) -> Dict[str, Any]:
        """
        Create a migration plan from project analysis.
        
        Args:
            analysis: ProjectAnalysis from AnalyzerAgent
            
        Returns:
            Migration plan dictionary
        """
        plan = await self.create_plan(analysis)
        return plan.model_dump()
    
    async def create_plan(self, analysis: ProjectAnalysis) -> MigrationPlan:
        """
        Create a comprehensive migration plan.
        
        Args:
            analysis: ProjectAnalysis from AnalyzerAgent
            
        Returns:
            MigrationPlan object
        """
        self.update_progress(0.0, "Creating migration plan")
        
        # Step 1: Determine Java project name and package
        self.update_progress(0.1, "Determining project structure")
        java_project_name = self._generate_project_name(analysis.project.name)
        java_package_base = self._generate_package_name(analysis.project.name)
        
        # Step 2: Map dependencies
        self.update_progress(0.3, "Mapping dependencies")
        maven_deps = self._map_dependencies(analysis.dependencies, analysis.project.project_type)
        
        # Step 3: Create file mappings
        self.update_progress(0.5, "Creating file mappings")
        file_mappings = self._create_file_mappings(analysis, java_package_base)
        
        # Step 4: Define migration phases
        self.update_progress(0.7, "Defining migration phases")
        phases = self._create_migration_phases(analysis)
        
        # Step 5: Use LLM for complex decisions if needed
        self.update_progress(0.9, "Finalizing plan")
        
        plan = MigrationPlan(
            java_project_name=java_project_name,
            java_package_base=java_package_base,
            spring_boot_version="3.2.0",
            java_version="17",
            maven_dependencies=maven_deps,
            phases=phases,
            file_plan=file_mappings
        )
        
        self.update_progress(1.0, "Migration plan complete")
        return plan
    
    def _generate_project_name(self, dotnet_name: str) -> str:
        """Generate Java-friendly project name."""
        # Convert to lowercase, replace dots and special chars with hyphens
        name = dotnet_name.lower()
        name = name.replace('.', '-').replace('_', '-')
        return name
    
    def _generate_package_name(self, dotnet_name: str) -> str:
        """Generate Java package name from .NET project name."""
        # Convert to lowercase, replace special chars
        name = dotnet_name.lower()
        name = name.replace('-', '.').replace('_', '.')
        
        # Ensure valid package name
        parts = [p for p in name.split('.') if p and p[0].isalpha()]
        
        if not parts:
            parts = ['app']
        
        # Add a prefix if it looks like just a project name
        if len(parts) == 1:
            return f"com.example.{parts[0]}"
        
        return '.'.join(parts)
    
    def _map_dependencies(
        self, 
        dotnet_deps: List[DependencyInfo],
        project_type: str
    ) -> List[Dict[str, str]]:
        """Map .NET dependencies to Maven dependencies."""
        maven_deps = []
        
        # Always include Spring Boot parent dependencies
        if project_type == "WebAPI":
            maven_deps.extend([
                {
                    "groupId": "org.springframework.boot",
                    "artifactId": "spring-boot-starter-web",
                    "version": ""  # Managed by parent
                },
                {
                    "groupId": "org.springframework.boot",
                    "artifactId": "spring-boot-starter-validation",
                    "version": ""
                }
            ])
        
        # Comprehensive mapping of NuGet → Maven
        dependency_map = {
            # Web
            "Microsoft.AspNetCore": ("org.springframework.boot", "spring-boot-starter-web"),
            "Microsoft.AspNetCore.Mvc": ("org.springframework.boot", "spring-boot-starter-web"),
            
            # Database
            "Microsoft.EntityFrameworkCore": ("org.springframework.boot", "spring-boot-starter-data-jpa"),
            "Microsoft.EntityFrameworkCore.SqlServer": ("com.microsoft.sqlserver", "mssql-jdbc"),
            "Microsoft.EntityFrameworkCore.InMemory": ("com.h2database", "h2"),
            "Npgsql.EntityFrameworkCore": ("org.postgresql", "postgresql"),
            "Pomelo.EntityFrameworkCore.MySql": ("com.mysql", "mysql-connector-j"),
            
            # Serialization
            "Newtonsoft.Json": ("com.fasterxml.jackson.core", "jackson-databind"),
            "System.Text.Json": None,  # Built into Java
            
            # Documentation
            "Swashbuckle.AspNetCore": ("org.springdoc", "springdoc-openapi-starter-webmvc-ui"),
            "NSwag": ("org.springdoc", "springdoc-openapi-starter-webmvc-ui"),
            
            # Logging
            "Serilog": ("ch.qos.logback", "logback-classic"),
            "Serilog.AspNetCore": ("ch.qos.logback", "logback-classic"),
            "NLog": ("ch.qos.logback", "logback-classic"),
            
            # Mapping
            "AutoMapper": ("org.mapstruct", "mapstruct"),
            "AutoMapper.Extensions": ("org.mapstruct", "mapstruct-processor"),
            
            # HTTP Client
            "RestSharp": ("org.springframework.boot", "spring-boot-starter-webflux"),
            
            # Caching
            "Microsoft.Extensions.Caching": ("org.springframework.boot", "spring-boot-starter-cache"),
            "StackExchange.Redis": ("org.springframework.boot", "spring-boot-starter-data-redis"),
            
            # Security
            "Microsoft.AspNetCore.Authentication": ("org.springframework.boot", "spring-boot-starter-security"),
            "Microsoft.AspNetCore.Identity": ("org.springframework.boot", "spring-boot-starter-security"),
        }
        
        added_artifacts = set()
        
        for dep in dotnet_deps:
            for nuget_pattern, maven_info in dependency_map.items():
                if nuget_pattern in dep.name and maven_info:
                    group_id, artifact_id = maven_info
                    artifact_key = f"{group_id}:{artifact_id}"
                    
                    if artifact_key not in added_artifacts:
                        maven_deps.append({
                            "groupId": group_id,
                            "artifactId": artifact_id,
                            "version": ""  # Use Spring Boot managed versions
                        })
                        added_artifacts.add(artifact_key)
        
        # Add testing dependencies
        maven_deps.extend([
            {
                "groupId": "org.springframework.boot",
                "artifactId": "spring-boot-starter-test",
                "version": "",
                "scope": "test"
            }
        ])
        
        return maven_deps
    
    def _create_file_mappings(
        self, 
        analysis: ProjectAnalysis,
        java_package_base: str
    ) -> List[Dict[str, str]]:
        """Create mappings from .NET files to Java files."""
        mappings = []
        
        # Convert package to path
        package_path = java_package_base.replace('.', '/')
        base_java_path = f"src/main/java/{package_path}"
        
        # Map controllers
        for controller in analysis.controllers:
            java_file = controller.name
            if not java_file.endswith('Controller'):
                java_file = f"{java_file}Controller"
            
            mappings.append({
                "source": controller.file_path,
                "target": f"{base_java_path}/controller/{java_file}.java",
                "type": "controller"
            })
        
        # Map services
        for service in analysis.services:
            java_file = service.name
            mappings.append({
                "source": service.file_path,
                "target": f"{base_java_path}/service/{java_file}.java",
                "type": "service"
            })
            
            # Also create interface if one exists
            if service.interface_name:
                mappings.append({
                    "source": service.file_path,
                    "target": f"{base_java_path}/service/{service.interface_name}.java",
                    "type": "interface"
                })
        
        # Map models
        for model in analysis.models:
            subpackage = "entity" if model.is_entity else "dto"
            mappings.append({
                "source": model.file_path,
                "target": f"{base_java_path}/{subpackage}/{model.name}.java",
                "type": subpackage
            })
        
        # Add config files
        mappings.append({
            "source": "appsettings.json",
            "target": "src/main/resources/application.properties",
            "type": "config"
        })
        
        # Add main application
        app_class_name = self._to_pascal_case(analysis.project.name.replace('.', '').replace('-', ''))
        mappings.append({
            "source": "Program.cs",
            "target": f"{base_java_path}/{app_class_name}Application.java",
            "type": "main"
        })
        
        return mappings
    
    def _create_migration_phases(self, analysis: ProjectAnalysis) -> List[Dict[str, Any]]:
        """Create ordered migration phases."""
        phases = []
        
        # Phase 1: Project skeleton
        phases.append({
            "phase": 1,
            "name": "Project Setup",
            "description": "Create Java project structure and pom.xml",
            "tasks": [
                "Create directory structure",
                "Generate pom.xml with dependencies",
                "Create application.properties",
                "Create main Application class"
            ]
        })
        
        # Phase 2: Models/DTOs
        if analysis.models:
            phases.append({
                "phase": 2,
                "name": "Models & DTOs",
                "description": "Migrate data transfer objects and entities",
                "tasks": [f"Migrate {m.name}" for m in analysis.models]
            })
        
        # Phase 3: Services
        if analysis.services:
            phases.append({
                "phase": 3,
                "name": "Services",
                "description": "Migrate business logic services",
                "tasks": [f"Migrate {s.name}" for s in analysis.services]
            })
        
        # Phase 4: Controllers
        if analysis.controllers:
            phases.append({
                "phase": 4,
                "name": "Controllers",
                "description": "Migrate API controllers and endpoints",
                "tasks": [f"Migrate {c.name}" for c in analysis.controllers]
            })
        
        # Phase 5: Configuration
        phases.append({
            "phase": 5,
            "name": "Configuration",
            "description": "Migrate configuration settings",
            "tasks": [
                "Migrate appsettings.json to application.properties",
                "Configure Spring Boot profiles"
            ]
        })
        
        # Phase 6: Testing
        phases.append({
            "phase": 6,
            "name": "Validation",
            "description": "Build, test, and validate migration",
            "tasks": [
                "Compile Java project",
                "Fix compilation errors",
                "Run application",
                "Test endpoints"
            ]
        })
        
        return phases
    
    def _to_pascal_case(self, s: str) -> str:
        """Convert string to PascalCase."""
        return ''.join(word.capitalize() for word in s.split('_'))
    
    async def generate_pom_xml(self, plan: MigrationPlan) -> str:
        """Generate pom.xml content for the Java project."""
        deps_xml = ""
        for dep in plan.maven_dependencies:
            scope = dep.get('scope', '')
            scope_xml = f"\n            <scope>{scope}</scope>" if scope else ""
            version_xml = f"\n            <version>{dep['version']}</version>" if dep['version'] else ""
            
            deps_xml += f"""
        <dependency>
            <groupId>{dep['groupId']}</groupId>
            <artifactId>{dep['artifactId']}</artifactId>{version_xml}{scope_xml}
        </dependency>"""
        
        pom_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<project xmlns="http://maven.apache.org/POM/4.0.0"
         xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
         xsi:schemaLocation="http://maven.apache.org/POM/4.0.0 https://maven.apache.org/xsd/maven-4.0.0.xsd">
    <modelVersion>4.0.0</modelVersion>
    
    <parent>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-parent</artifactId>
        <version>{plan.spring_boot_version}</version>
        <relativePath/>
    </parent>
    
    <groupId>{plan.java_package_base}</groupId>
    <artifactId>{plan.java_project_name}</artifactId>
    <version>0.0.1-SNAPSHOT</version>
    <name>{plan.java_project_name}</name>
    <description>Migrated from .NET</description>
    
    <properties>
        <java.version>{plan.java_version}</java.version>
    </properties>
    
    <dependencies>{deps_xml}
    </dependencies>
    
    <build>
        <plugins>
            <plugin>
                <groupId>org.springframework.boot</groupId>
                <artifactId>spring-boot-maven-plugin</artifactId>
            </plugin>
        </plugins>
    </build>
</project>
"""
        return pom_xml
