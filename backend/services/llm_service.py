"""
LLM Service for Vertex AI integration.
Uses Google Cloud's gemini-2.5-pro model.
"""

import json
import asyncio
from typing import Any, Dict, Optional
import logging

import vertexai
from vertexai.generative_models import GenerativeModel, GenerationConfig

from config import (
    GCP_PROJECT_ID,
    GCP_LOCATION,
    LLM_MODEL,
    LLM_MAX_TOKENS,
    LLM_TEMPERATURE,
)

logger = logging.getLogger(__name__)


class LLMService:
    """
    Service for interacting with Vertex AI's Gemini model.
    Uses Application Default Credentials (ADC) for authentication.
    """
    
    def __init__(self):
        """Initialize the LLM service with Vertex AI."""
        self._initialized = False
        self._model = None
        self._initialize()
    
    def _initialize(self):
        """Initialize Vertex AI and the generative model."""
        try:
            vertexai.init(
                project=GCP_PROJECT_ID,
                location=GCP_LOCATION
            )
            
            self._model = GenerativeModel(LLM_MODEL)
            self._initialized = True
            logger.info(f"LLM Service initialized with model: {LLM_MODEL}")
            
        except Exception as e:
            logger.error(f"Failed to initialize LLM service: {e}")
            self._initialized = False
    
    def is_initialized(self) -> bool:
        """Check if the service is properly initialized."""
        return self._initialized
    
    async def generate(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Generate a text response from the LLM.
        
        Args:
            prompt: The user prompt
            system_instruction: Optional system instruction
            temperature: Optional temperature override
            max_tokens: Optional max tokens override
            
        Returns:
            The generated text response
        """
        if not self._initialized:
            raise RuntimeError("LLM service not initialized")
        
        config = GenerationConfig(
            temperature=temperature or LLM_TEMPERATURE,
            max_output_tokens=max_tokens or LLM_MAX_TOKENS,
        )
        
        try:
            # Create model with system instruction if provided
            if system_instruction:
                model = GenerativeModel(
                    LLM_MODEL,
                    system_instruction=system_instruction
                )
            else:
                model = self._model
            
            # Run generation in thread pool to not block
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config=config
            )
            
            return response.text
            
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise
    
    async def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate a JSON response from the LLM.
        
        Adds JSON formatting instructions and parses the response.
        
        Args:
            prompt: The user prompt
            system_instruction: Optional system instruction
            **kwargs: Additional arguments for generate()
            
        Returns:
            Parsed JSON dictionary
        """
        json_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with valid JSON. No markdown, no explanation, just the JSON object.
"""
        
        response = await self.generate(
            json_prompt,
            system_instruction=system_instruction,
            **kwargs
        )
        
        # Clean up response (remove markdown code blocks if present)
        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Raw response: {response}")
            raise ValueError(f"LLM did not return valid JSON: {e}")
    
    async def generate_code(
        self,
        prompt: str,
        language: str = "java",
        **kwargs
    ) -> str:
        """
        Generate code from the LLM.
        
        Args:
            prompt: The code generation prompt
            language: Target programming language
            **kwargs: Additional arguments for generate()
            
        Returns:
            Generated code (extracted from markdown if needed)
        """
        code_prompt = f"""{prompt}

IMPORTANT: Respond ONLY with the code. Use a ```{language} code block.
Do not include any explanations before or after the code.
"""
        
        response = await self.generate(code_prompt, **kwargs)
        
        # Extract code from markdown block
        cleaned = response.strip()
        
        # Try to extract from code block
        import re
        code_pattern = rf"```{language}?\s*(.*?)```"
        match = re.search(code_pattern, cleaned, re.DOTALL | re.IGNORECASE)
        
        if match:
            return match.group(1).strip()
        
        # If no code block, return as-is (might already be clean)
        return cleaned


# Prompt templates for different agents
PROMPT_TEMPLATES = {
    "analyze_project": """
You are an expert .NET developer. Analyze the following .NET project structure and code.

Project Structure:
{structure}

Files Content:
{files}

Provide a comprehensive analysis including:
1. Project type (Web API, MVC, Console, etc.)
2. Framework version (.NET Core, .NET 5/6/7/8, Framework)
3. Main dependencies (NuGet packages)
4. Controllers and their endpoints
5. Services and their responsibilities
6. Models/DTOs
7. Database context if present
8. Configuration files
9. Any patterns used (Repository, DI, etc.)
10. Potential migration challenges
""",

    "create_migration_plan": """
You are an expert in both .NET and Java/Spring Boot development.

Based on this .NET project analysis:
{analysis}

Create a detailed migration plan to convert this to a Spring Boot Java application.

Include:
1. Java project structure (packages, modules)
2. Dependency mappings (NuGet → Maven)
3. Code pattern translations
4. Configuration file mappings
5. Migration sequence (what to migrate first)
6. Potential challenges and solutions
""",

    "translate_code": """
You are an expert in converting C# code to Java.

Convert the following C# code to equivalent Java code for a Spring Boot application.

C# Code:
```csharp
{csharp_code}
```

Context:
- Target: Spring Boot 3.x with Java 17+
- Use appropriate Spring annotations
- Maintain the same functionality
- Use Java naming conventions (camelCase for methods)
- Add necessary imports

Provide only the Java code.
""",

    "fix_error": """
You are an expert Java developer debugging a Spring Boot application.

The following error occurred during compilation/runtime:

Error:
{error}

Related code:
```java
{code}
```

Project context:
{context}

Previous fix attempts:
{previous_attempts}

Analyze the error and provide:
1. Root cause
2. The corrected code
3. Explanation of the fix
"""
}
