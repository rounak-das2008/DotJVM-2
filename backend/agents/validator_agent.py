"""
Validator Agent - Builds, tests, and fixes the migrated Java project.
This is the most critical agent - it ensures the migration actually works.
"""

import re
from typing import Any, Dict, List, Optional
from pathlib import Path

from .base_agent import BaseAgent
from services.terminal_service import TerminalService, CommandResult
from services.knowledge_base import KnowledgeBase
from models.migration import ValidationError, FixAttempt
from config import AGENT_MAX_ITERATIONS


class ValidatorAgent(BaseAgent):
    """
    Agent responsible for validating and fixing the migrated project.
    
    Features:
    - Compiles the Java project
    - Parses compilation errors
    - Uses LLM to generate fixes
    - Learns from successful fixes
    - Iterates until build succeeds
    """
    
    def __init__(self, llm_service, knowledge_base: KnowledgeBase):
        super().__init__(llm_service, "ValidatorAgent")
        self.knowledge_base = knowledge_base
        self.terminal = TerminalService(require_approval=False)  # Auto-approve for POC
        self.fix_attempts: List[FixAttempt] = []
        self.max_iterations = AGENT_MAX_ITERATIONS
    
    async def run(
        self, 
        project_path: str,
        max_iterations: int = None
    ) -> Dict[str, Any]:
        """
        Validate and fix the Java project.
        
        Args:
            project_path: Path to the Java project
            max_iterations: Maximum fix iterations
            
        Returns:
            Validation result
        """
        return await self.validate_and_fix(project_path, max_iterations)
    
    async def validate_and_fix(
        self,
        project_path: str,
        max_iterations: int = None
    ) -> Dict[str, Any]:
        """
        Main validation loop: build → fix → repeat.
        """
        self.update_progress(0.0, "Starting validation")
        
        project_dir = Path(project_path)
        max_iter = max_iterations or self.max_iterations
        
        for iteration in range(max_iter):
            progress = (iteration / max_iter) * 0.9
            self.update_progress(progress, f"Validation iteration {iteration + 1}/{max_iter}")
            
            # Step 1: Compile
            self.log_info(f"Iteration {iteration + 1}: Compiling project...")
            compile_result = await self._compile_project(project_dir)
            
            if compile_result.return_code == 0:
                self.log_info("Compilation successful!")
                self.update_progress(0.95, "Compilation successful, running application")
                
                # Try to run the application
                run_result = await self._test_application(project_dir)
                
                self.update_progress(1.0, "Validation complete")
                return {
                    "status": "success",
                    "iterations": iteration + 1,
                    "fixes_applied": len(self.fix_attempts),
                    "compile_output": compile_result.stdout,
                    "run_result": {
                        "success": run_result.return_code == 0 or "Started" in run_result.stdout,
                        "output": run_result.stdout[:2000] if run_result.stdout else ""
                    }
                }
            
            # Step 2: Parse errors
            errors = self._parse_compile_errors(compile_result)
            
            if not errors:
                self.log_warning("Compilation failed but no parseable errors found")
                self.log_info(f"Stderr: {compile_result.stderr[:1000]}")
                
                # Try a generic fix
                errors = [ValidationError(
                    file="unknown",
                    message=compile_result.stderr[:500] if compile_result.stderr else "Unknown error"
                )]
            
            self.log_info(f"Found {len(errors)} errors to fix")
            
            # Step 3: Fix errors
            for error in errors[:5]:  # Fix up to 5 errors per iteration
                fixed = await self._fix_error(project_dir, error)
                if not fixed:
                    self.log_warning(f"Could not fix: {error.message[:100]}")
        
        # Max iterations reached
        self.update_progress(1.0, "Max iterations reached")
        return {
            "status": "failed",
            "iterations": max_iter,
            "fixes_applied": len(self.fix_attempts),
            "remaining_errors": [e.model_dump() for e in errors] if errors else []
        }
    
    async def _compile_project(self, project_dir: Path) -> CommandResult:
        """Compile the Maven project."""
        return await self.terminal.execute_maven(
            "clean compile -q",
            str(project_dir),
            timeout=120
        )
    
    async def _test_application(self, project_dir: Path) -> CommandResult:
        """Try to start the Spring Boot application."""
        # Run with a short timeout - we just want to see if it starts
        result = await self.terminal.execute(
            "mvn spring-boot:run -Dspring-boot.run.arguments=--server.port=0",
            cwd=str(project_dir),
            timeout=30  # Short timeout - just checking startup
        )
        
        return result
    
    def _parse_compile_errors(self, result: CommandResult) -> List[ValidationError]:
        """Parse Maven compilation errors."""
        errors = []
        
        # Combine stdout and stderr
        output = f"{result.stdout}\n{result.stderr}"
        
        # Pattern for Maven/javac errors
        # [ERROR] /path/to/File.java:[line,col] error message
        error_pattern = r'\[ERROR\]\s*([^:]+\.java):\[(\d+),(\d+)\]\s*(.+?)(?=\[ERROR\]|\[INFO\]|$)'
        
        for match in re.finditer(error_pattern, output, re.DOTALL):
            file_path = match.group(1).strip()
            line = int(match.group(2))
            column = int(match.group(3))
            message = match.group(4).strip()
            
            # Clean up message
            message = re.sub(r'\s+', ' ', message)
            
            errors.append(ValidationError(
                file=file_path,
                line=line,
                column=column,
                message=message
            ))
        
        # Also try simpler pattern
        simple_pattern = r'\[ERROR\]\s*(.+?\.java):\[?(\d+)[,\]]?\s*(.+)'
        if not errors:
            for match in re.finditer(simple_pattern, output):
                errors.append(ValidationError(
                    file=match.group(1).strip(),
                    line=int(match.group(2)),
                    message=match.group(3).strip()
                ))
        
        # Try to catch generic errors
        if not errors and "error:" in output.lower():
            generic_pattern = r'error:\s*(.+?)(?:\n|$)'
            for match in re.finditer(generic_pattern, output, re.IGNORECASE):
                errors.append(ValidationError(
                    file="unknown",
                    message=match.group(1).strip()
                ))
        
        return errors
    
    async def _fix_error(
        self, 
        project_dir: Path, 
        error: ValidationError
    ) -> bool:
        """Attempt to fix a single error."""
        
        # Step 1: Check knowledge base for known fix
        known_fix = self.knowledge_base.find_similar_error(
            error.message,
            context="Java/Spring Boot compilation"
        )
        
        if known_fix:
            self.log_info(f"Found known fix pattern: {known_fix.id}")
            success = await self._apply_known_fix(project_dir, error, known_fix)
            
            if success:
                self.knowledge_base.record_success(known_fix.id)
                return True
            else:
                self.knowledge_base.record_failure(known_fix.id)
        
        # Step 2: Use LLM to generate fix
        self.log_info(f"Generating fix with LLM for: {error.message[:100]}")
        
        # Read the problematic file
        file_content = None
        file_path = None
        
        if error.file != "unknown":
            # Try to find the file
            possible_paths = [
                project_dir / error.file,
                Path(error.file)
            ]
            
            for p in possible_paths:
                if p.exists():
                    file_path = p
                    file_content = p.read_text(encoding='utf-8')
                    break
        
        if not file_content:
            # Try to find file by name
            file_name = Path(error.file).name if error.file != "unknown" else None
            if file_name:
                for java_file in project_dir.glob(f"**/{file_name}"):
                    file_path = java_file
                    file_content = java_file.read_text(encoding='utf-8')
                    break
        
        if not file_content:
            self.log_warning(f"Could not find file: {error.file}")
            return False
        
        # Generate fix using LLM
        fix_result = await self._generate_fix(error, file_content, file_path)
        
        if fix_result:
            fixed_code, fix_description = fix_result
            
            # Apply the fix
            try:
                file_path.write_text(fixed_code, encoding='utf-8')
                self.log_info(f"Applied fix: {fix_description[:100]}")
                
                # Record the attempt
                self.fix_attempts.append(FixAttempt(
                    error=error,
                    fix_description=fix_description,
                    code_change=fixed_code[:500],
                    success=True  # Will be verified on next compile
                ))
                
                # Learn from this fix
                self._learn_from_fix(error, fix_description, file_content, fixed_code)
                
                return True
                
            except Exception as e:
                self.log_error(f"Failed to apply fix: {e}")
        
        return False
    
    async def _apply_known_fix(
        self,
        project_dir: Path,
        error: ValidationError,
        known_fix
    ) -> bool:
        """Apply a known fix from the knowledge base."""
        
        if not known_fix.code_after:
            return False
        
        # Find the file
        file_path = None
        if error.file != "unknown":
            possible_paths = [
                project_dir / error.file,
                Path(error.file)
            ]
            for p in possible_paths:
                if p.exists():
                    file_path = p
                    break
        
        if not file_path:
            return False
        
        # Read current content
        content = file_path.read_text(encoding='utf-8')
        
        # If we have code_before, try direct replacement
        if known_fix.code_before and known_fix.code_before in content:
            new_content = content.replace(known_fix.code_before, known_fix.code_after)
            file_path.write_text(new_content, encoding='utf-8')
            return True
        
        return False
    
    async def _generate_fix(
        self,
        error: ValidationError,
        file_content: str,
        file_path: Path
    ) -> Optional[tuple[str, str]]:
        """Use LLM to generate a fix for the error."""
        
        # Get context around the error line
        lines = file_content.split('\n')
        error_line = error.line or 1
        start = max(0, error_line - 5)
        end = min(len(lines), error_line + 5)
        context = '\n'.join(lines[start:end])
        
        # Previous attempts context
        prev_attempts = ""
        if self.fix_attempts:
            recent = self.fix_attempts[-3:]
            prev_attempts = "\n".join([
                f"- {a.fix_description}" for a in recent
            ])
        
        prompt = f"""Fix this Java compilation error in a Spring Boot application.

File: {file_path.name}
Error at line {error.line}: {error.message}

Code around error:
```java
{context}
```

Full file content:
```java
{file_content}
```

Previous fix attempts:
{prev_attempts or "None"}

Provide:
1. A brief explanation of the fix (one line)
2. The complete corrected file content

Format your response as:
FIX_DESCRIPTION: [one line description]
FIXED_CODE:
```java
[complete fixed file]
```
"""

        try:
            response = await self.llm_service.generate(prompt)
            
            # Parse response
            desc_match = re.search(r'FIX_DESCRIPTION:\s*(.+?)(?:\n|FIXED_CODE)', response, re.DOTALL)
            code_match = re.search(r'```java\s*(.*?)```', response, re.DOTALL)
            
            if code_match:
                fixed_code = code_match.group(1).strip()
                description = desc_match.group(1).strip() if desc_match else "LLM-generated fix"
                return (fixed_code, description)
                
        except Exception as e:
            self.log_error(f"Failed to generate fix: {e}")
        
        return None
    
    def _learn_from_fix(
        self,
        error: ValidationError,
        fix_description: str,
        original_code: str,
        fixed_code: str
    ):
        """Store the fix in knowledge base for future use."""
        
        # Extract a signature from the error
        error_signature = self._extract_error_signature(error.message)
        
        # Only learn if we can extract meaningful info
        if error_signature and len(fixed_code) < 10000:
            self.knowledge_base.add_error_pattern(
                error_signature=error_signature,
                error_message=error.message,
                context="Java/Spring Boot compilation",
                root_cause=fix_description,
                solution=fix_description,
                code_before=original_code[:1000] if original_code else None,
                code_after=fixed_code[:1000] if fixed_code else None
            )
    
    def _extract_error_signature(self, error_message: str) -> str:
        """Extract a reusable signature from an error message."""
        
        # Remove specific names/paths
        signature = error_message
        
        # Replace specific class/method names with placeholders
        signature = re.sub(r'\b[A-Z][a-zA-Z]+\b', 'CLASS', signature)
        signature = re.sub(r'\b[a-z][a-zA-Z]+\b', 'method', signature)
        
        # Normalize whitespace
        signature = ' '.join(signature.split())
        
        # Limit length
        return signature[:200]
    
    async def validate_endpoints(
        self,
        project_dir: Path,
        endpoints: List[Dict[str, str]],
        base_url: str = "http://localhost:8080"
    ) -> Dict[str, Any]:
        """
        Validate that endpoints respond correctly.
        
        This would be used after the application starts successfully.
        """
        # For POC, just return placeholder
        # In production, would actually test each endpoint
        return {
            "status": "not_implemented",
            "message": "Endpoint testing will be implemented in future version"
        }
