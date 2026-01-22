"""
Migrator Agent - Translates C# code to Java/Spring Boot.
"""

import os
from typing import Any, Dict, List
from pathlib import Path

from .base_agent import BaseAgent
from models.project import ProjectAnalysis
from models.migration import MigrationPlan


class MigratorAgent(BaseAgent):
    """
    Agent responsible for actual code migration.
    
    Takes the migration plan and:
    - Creates Java project structure
    - Translates C# files to Java
    - Generates pom.xml
    - Creates configuration files
    """
    
    def __init__(self, llm_service):
        super().__init__(llm_service, "MigratorAgent")
    
    async def run(
        self, 
        analysis: ProjectAnalysis,
        plan: MigrationPlan,
        output_path: str
    ) -> Dict[str, Any]:
        """
        Execute the migration.
        
        Args:
            analysis: Project analysis from AnalyzerAgent
            plan: Migration plan from ArchitectAgent
            output_path: Where to create the Java project
            
        Returns:
            Migration result with created files
        """
        return await self.migrate(analysis, plan, output_path)
    
    async def migrate(
        self,
        analysis: ProjectAnalysis,
        plan: MigrationPlan,
        output_path: str
    ) -> Dict[str, Any]:
        """
        Perform the complete migration.
        """
        self.update_progress(0.0, "Starting migration")
        
        output_dir = Path(output_path)
        source_dir = Path(analysis.project.path)
        
        created_files = []
        errors = []
        
        # Step 1: Create project structure
        self.update_progress(0.1, "Creating project structure")
        await self._create_project_structure(output_dir, plan)
        
        # Step 2: Generate pom.xml
        self.update_progress(0.15, "Generating pom.xml")
        pom_path = await self._generate_pom(output_dir, plan)
        created_files.append(pom_path)
        
        # Step 3: Create main application class
        self.update_progress(0.2, "Creating main application")
        main_path = await self._create_main_application(output_dir, plan, analysis)
        created_files.append(main_path)
        
        # Step 4: Migrate models
        self.update_progress(0.3, "Migrating models")
        for i, model in enumerate(analysis.models):
            try:
                path = await self._migrate_model(source_dir, output_dir, model, plan)
                created_files.append(path)
            except Exception as e:
                errors.append(f"Failed to migrate model {model.name}: {e}")
        
        # Step 5: Migrate services
        self.update_progress(0.5, "Migrating services")
        for i, service in enumerate(analysis.services):
            try:
                path = await self._migrate_service(source_dir, output_dir, service, plan)
                created_files.append(path)
            except Exception as e:
                errors.append(f"Failed to migrate service {service.name}: {e}")
        
        # Step 6: Migrate controllers
        self.update_progress(0.7, "Migrating controllers")
        for i, controller in enumerate(analysis.controllers):
            try:
                path = await self._migrate_controller(source_dir, output_dir, controller, plan, analysis)
                created_files.append(path)
            except Exception as e:
                errors.append(f"Failed to migrate controller {controller.name}: {e}")
        
        # Step 7: Create application.properties
        self.update_progress(0.9, "Creating configuration")
        config_path = await self._create_application_properties(source_dir, output_dir, analysis)
        created_files.append(config_path)
        
        self.update_progress(1.0, "Migration complete")
        
        return {
            "status": "completed" if not errors else "completed_with_errors",
            "output_path": str(output_dir),
            "created_files": created_files,
            "errors": errors
        }
    
    async def _create_project_structure(self, output_dir: Path, plan: MigrationPlan):
        """Create the Java project directory structure."""
        package_path = plan.java_package_base.replace('.', '/')
        
        directories = [
            f"src/main/java/{package_path}/controller",
            f"src/main/java/{package_path}/service",
            f"src/main/java/{package_path}/dto",
            f"src/main/java/{package_path}/entity",
            f"src/main/java/{package_path}/config",
            "src/main/resources",
            f"src/test/java/{package_path}",
        ]
        
        for dir_path in directories:
            (output_dir / dir_path).mkdir(parents=True, exist_ok=True)
    
    async def _generate_pom(self, output_dir: Path, plan: MigrationPlan) -> str:
        """Generate pom.xml file."""
        from .architect_agent import ArchitectAgent
        
        # Create a temporary architect to generate pom
        architect = ArchitectAgent(self.llm_service)
        pom_content = await architect.generate_pom_xml(plan)
        
        pom_path = output_dir / "pom.xml"
        pom_path.write_text(pom_content, encoding='utf-8')
        
        return str(pom_path)
    
    async def _create_main_application(
        self, 
        output_dir: Path, 
        plan: MigrationPlan,
        analysis: ProjectAnalysis
    ) -> str:
        """Create the Spring Boot main application class."""
        package_path = plan.java_package_base.replace('.', '/')
        class_name = self._to_pascal_case(plan.java_project_name.replace('-', '_')) + "Application"
        
        content = f"""package {plan.java_package_base};

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class {class_name} {{

    public static void main(String[] args) {{
        SpringApplication.run({class_name}.class, args);
    }}
}}
"""
        
        file_path = output_dir / f"src/main/java/{package_path}/{class_name}.java"
        file_path.write_text(content, encoding='utf-8')
        
        return str(file_path)
    
    async def _migrate_model(
        self,
        source_dir: Path,
        output_dir: Path,
        model,
        plan: MigrationPlan
    ) -> str:
        """Migrate a single model/DTO."""
        # Read source file
        source_path = source_dir / model.file_path
        if source_path.exists():
            csharp_code = source_path.read_text(encoding='utf-8')
        else:
            # Construct from model info
            csharp_code = self._construct_model_code(model)
        
        # Use LLM to translate
        subpackage = "entity" if model.is_entity else "dto"
        full_package = f"{plan.java_package_base}.{subpackage}"
        
        java_code = await self._translate_to_java(
            csharp_code, 
            "model",
            model.name,
            full_package,
            model.is_entity
        )
        
        # Write output
        package_path = full_package.replace('.', '/')
        file_path = output_dir / f"src/main/java/{package_path}/{model.name}.java"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(java_code, encoding='utf-8')
        
        return str(file_path)
    
    async def _migrate_service(
        self,
        source_dir: Path,
        output_dir: Path,
        service,
        plan: MigrationPlan
    ) -> str:
        """Migrate a single service."""
        source_path = source_dir / service.file_path
        if source_path.exists():
            csharp_code = source_path.read_text(encoding='utf-8')
        else:
            csharp_code = f"// Service: {service.name}"
        
        full_package = f"{plan.java_package_base}.service"
        
        java_code = await self._translate_to_java(
            csharp_code,
            "service",
            service.name,
            full_package
        )
        
        package_path = full_package.replace('.', '/')
        file_path = output_dir / f"src/main/java/{package_path}/{service.name}.java"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(java_code, encoding='utf-8')
        
        return str(file_path)
    
    async def _migrate_controller(
        self,
        source_dir: Path,
        output_dir: Path,
        controller,
        plan: MigrationPlan,
        analysis: ProjectAnalysis
    ) -> str:
        """Migrate a single controller."""
        source_path = source_dir / controller.file_path
        if source_path.exists():
            csharp_code = source_path.read_text(encoding='utf-8')
        else:
            csharp_code = f"// Controller: {controller.name}"
        
        full_package = f"{plan.java_package_base}.controller"
        
        # Include endpoint info for better translation
        endpoint_info = "\n".join([
            f"// Endpoint: {e.http_method} {e.route} -> {e.method_name}"
            for e in controller.endpoints
        ])
        
        java_code = await self._translate_to_java(
            f"{endpoint_info}\n\n{csharp_code}",
            "controller",
            controller.name,
            full_package
        )
        
        package_path = full_package.replace('.', '/')
        file_path = output_dir / f"src/main/java/{package_path}/{controller.name}.java"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(java_code, encoding='utf-8')
        
        return str(file_path)
    
    async def _translate_to_java(
        self,
        csharp_code: str,
        component_type: str,
        class_name: str,
        package_name: str,
        is_entity: bool = False
    ) -> str:
        """Use LLM to translate C# code to Java."""
        
        annotations = ""
        imports = ""
        
        if component_type == "controller":
            annotations = "@RestController"
            imports = """import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;
import org.springframework.beans.factory.annotation.Autowired;
import java.util.List;"""
        elif component_type == "service":
            annotations = "@Service"
            imports = """import org.springframework.stereotype.Service;
import org.springframework.beans.factory.annotation.Autowired;
import java.util.List;
import java.util.Optional;"""
        elif component_type == "model" and is_entity:
            annotations = "@Entity"
            imports = """import jakarta.persistence.*;
import java.util.Objects;"""
        else:
            imports = "import java.util.List;"
        
        prompt = f"""Convert this C# code to Java for a Spring Boot application.

C# Code:
```csharp
{csharp_code}
```

Requirements:
- Package: {package_name}
- Class name: {class_name}
- Component type: {component_type}
- Use Spring Boot 3.x annotations
- Use Java 17+ features
- Convert properties to getters/setters or use Lombok if simple
- Convert LINQ to Java Streams
- Convert async/await to synchronous (or CompletableFuture)
- Use camelCase for methods (not PascalCase)
- Add @RequestBody, @PathVariable, @RequestParam annotations as needed

Standard imports to include:
```java
{imports}
```

Main annotation: {annotations}

Provide ONLY the complete Java class code, no explanations.
"""

        try:
            java_code = await self.llm_service.generate_code(prompt, language="java")
            return java_code
        except Exception as e:
            self.log_error(f"Translation failed for {class_name}: {e}")
            # Return a stub
            return self._generate_stub(class_name, package_name, component_type, is_entity)
    
    def _generate_stub(
        self, 
        class_name: str, 
        package_name: str, 
        component_type: str,
        is_entity: bool = False
    ) -> str:
        """Generate a stub class when translation fails."""
        if component_type == "controller":
            return f"""package {package_name};

import org.springframework.web.bind.annotation.*;
import org.springframework.http.ResponseEntity;

@RestController
@RequestMapping("/api")
public class {class_name} {{
    
    // TODO: Implement endpoints
    @GetMapping("/health")
    public ResponseEntity<String> health() {{
        return ResponseEntity.ok("OK");
    }}
}}
"""
        elif component_type == "service":
            return f"""package {package_name};

import org.springframework.stereotype.Service;

@Service
public class {class_name} {{
    
    // TODO: Implement service methods
}}
"""
        elif is_entity:
            return f"""package {package_name};

import jakarta.persistence.*;

@Entity
@Table(name = "{class_name.lower()}s")
public class {class_name} {{
    
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    
    // TODO: Add fields
    
    public Long getId() {{ return id; }}
    public void setId(Long id) {{ this.id = id; }}
}}
"""
        else:
            return f"""package {package_name};

public class {class_name} {{
    
    // TODO: Add fields and methods
}}
"""
    
    def _construct_model_code(self, model) -> str:
        """Construct C# model code from model info."""
        props = "\n    ".join([
            f"public {p['type']} {p['name']} {{ get; set; }}"
            for p in model.properties
        ])
        
        return f"""public class {model.name}
{{
    {props}
}}
"""
    
    async def _create_application_properties(
        self,
        source_dir: Path,
        output_dir: Path,
        analysis: ProjectAnalysis
    ) -> str:
        """Create application.properties from appsettings.json."""
        properties = []
        
        # Default properties
        properties.extend([
            "# Application Configuration",
            f"spring.application.name={analysis.project.name}",
            "",
            "# Server Configuration",
            "server.port=8080",
            "",
        ])
        
        # Try to read appsettings.json
        appsettings_path = source_dir / "appsettings.json"
        if appsettings_path.exists():
            try:
                import json
                with open(appsettings_path, 'r') as f:
                    settings = json.load(f)
                
                # Convert common settings
                if 'Logging' in settings:
                    properties.append("# Logging")
                    properties.append("logging.level.root=INFO")
                    properties.append("")
                
                if 'ConnectionStrings' in settings:
                    properties.append("# Database (TODO: Configure)")
                    properties.append("# spring.datasource.url=jdbc:...")
                    properties.append("# spring.datasource.username=")
                    properties.append("# spring.datasource.password=")
                    properties.append("")
                    
            except Exception as e:
                self.log_warning(f"Could not parse appsettings.json: {e}")
        
        # Add common development properties
        properties.extend([
            "# Development Settings",
            "spring.devtools.restart.enabled=true",
        ])
        
        content = "\n".join(properties)
        
        file_path = output_dir / "src/main/resources/application.properties"
        file_path.write_text(content, encoding='utf-8')
        
        return str(file_path)
    
    def _to_pascal_case(self, s: str) -> str:
        """Convert string to PascalCase."""
        return ''.join(word.capitalize() for word in s.split('_'))
