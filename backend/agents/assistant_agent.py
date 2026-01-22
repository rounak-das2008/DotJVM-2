"""
Assistant Agent - Chat interface for post-migration support.
"""

from typing import Any, Dict, Optional
from pathlib import Path

from .base_agent import BaseAgent


class AssistantAgent(BaseAgent):
    """
    Agent for post-migration chat interactions.
    
    Features:
    - Answer questions about migrated code
    - Make modifications on request
    - Explain migration decisions
    """
    
    def __init__(self, llm_service):
        super().__init__(llm_service, "AssistantAgent")
        self.context_files: Dict[str, str] = {}
    
    async def run(self, message: str, context_path: str = None) -> Dict[str, Any]:
        """
        Handle a chat message.
        """
        response = await self.chat(message, context_path)
        return {"response": response}
    
    async def chat(
        self,
        message: str,
        context_path: Optional[str] = None
    ) -> str:
        """
        Process a chat message and return response.
        
        Args:
            message: User's message
            context_path: Optional path to Java project for context
            
        Returns:
            Assistant's response
        """
        self.update_progress(0.0, "Processing message")
        
        # Load context if provided
        if context_path:
            await self._load_context(context_path)
        
        # Determine intent
        intent = self._classify_intent(message)
        
        if intent == "modify":
            response = await self._handle_modification(message)
        elif intent == "explain":
            response = await self._handle_explanation(message)
        elif intent == "question":
            response = await self._handle_question(message)
        else:
            response = await self._handle_general(message)
        
        self.update_progress(1.0, "Response generated")
        return response
    
    def _classify_intent(self, message: str) -> str:
        """Classify the user's intent."""
        message_lower = message.lower()
        
        modify_keywords = ['add', 'create', 'modify', 'change', 'update', 'delete', 'remove', 'implement']
        explain_keywords = ['why', 'explain', 'how does', 'what does', 'understand']
        question_keywords = ['what', 'where', 'which', 'how', 'can you', 'is there']
        
        if any(kw in message_lower for kw in modify_keywords):
            return "modify"
        elif any(kw in message_lower for kw in explain_keywords):
            return "explain"
        elif any(kw in message_lower for kw in question_keywords):
            return "question"
        else:
            return "general"
    
    async def _load_context(self, project_path: str):
        """Load Java project files for context."""
        project_dir = Path(project_path)
        
        if not project_dir.exists():
            return
        
        # Load key files
        for java_file in project_dir.glob("**/*.java"):
            if 'target' in java_file.parts:
                continue
            
            try:
                rel_path = java_file.relative_to(project_dir)
                self.context_files[str(rel_path)] = java_file.read_text(encoding='utf-8')
            except Exception as e:
                self.log_warning(f"Could not load {java_file}: {e}")
        
        # Also load pom.xml
        pom_file = project_dir / "pom.xml"
        if pom_file.exists():
            self.context_files["pom.xml"] = pom_file.read_text(encoding='utf-8')
        
        # Load application.properties
        props_file = project_dir / "src/main/resources/application.properties"
        if props_file.exists():
            self.context_files["application.properties"] = props_file.read_text(encoding='utf-8')
    
    async def _handle_modification(self, message: str) -> str:
        """Handle code modification requests."""
        
        context = self._build_context_string()
        
        prompt = f"""You are a helpful Java/Spring Boot developer assistant.
The user wants to modify their migrated Spring Boot project.

Current project files:
{context}

User request: {message}

Provide:
1. What changes need to be made
2. The modified code (if applicable)
3. Any additional steps the user should take

Be specific and provide complete code snippets.
"""

        return await self.llm_service.generate(prompt)
    
    async def _handle_explanation(self, message: str) -> str:
        """Handle explanation requests about the code."""
        
        context = self._build_context_string()
        
        prompt = f"""You are an expert developer explaining a Spring Boot application 
that was migrated from .NET/C#.

Project files:
{context}

User question: {message}

Explain clearly, referencing specific code when helpful.
If comparing to .NET patterns, explain the differences.
"""

        return await self.llm_service.generate(prompt)
    
    async def _handle_question(self, message: str) -> str:
        """Handle general questions about the project."""
        
        context = self._build_context_string()
        
        prompt = f"""You are a helpful assistant for a Spring Boot project 
that was migrated from .NET.

Project files:
{context}

User question: {message}

Answer concisely and accurately based on the code.
"""

        return await self.llm_service.generate(prompt)
    
    async def _handle_general(self, message: str) -> str:
        """Handle general conversation."""
        
        prompt = f"""You are a helpful assistant for .NET to Java migration projects.

User message: {message}

Respond helpfully. If you need more context about their project, ask.
"""

        return await self.llm_service.generate(prompt)
    
    def _build_context_string(self) -> str:
        """Build a context string from loaded files."""
        if not self.context_files:
            return "No project files loaded."
        
        parts = []
        for path, content in self.context_files.items():
            # Truncate large files
            if len(content) > 2000:
                content = content[:2000] + "\n... (truncated)"
            parts.append(f"=== {path} ===\n{content}")
        
        return "\n\n".join(parts)
    
    async def apply_modification(
        self,
        project_path: str,
        file_path: str,
        new_content: str
    ) -> Dict[str, Any]:
        """
        Apply a code modification to a file.
        
        Args:
            project_path: Path to the project
            file_path: Relative path to the file
            new_content: New file content
            
        Returns:
            Result of the modification
        """
        full_path = Path(project_path) / file_path
        
        try:
            # Backup original
            if full_path.exists():
                backup_path = full_path.with_suffix(full_path.suffix + '.bak')
                backup_path.write_text(full_path.read_text(encoding='utf-8'), encoding='utf-8')
            
            # Write new content
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(new_content, encoding='utf-8')
            
            return {
                "status": "success",
                "file": str(file_path),
                "message": f"Modified {file_path}"
            }
            
        except Exception as e:
            return {
                "status": "error",
                "message": str(e)
            }
