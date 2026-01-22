"""
Terminal Service for executing commands in a sandboxed environment.
Used by the Validator Agent to run build/test commands.
"""

import asyncio
import subprocess
import os
import logging
from typing import Optional, Tuple, Callable
from dataclasses import dataclass

from config import ALLOWED_COMMANDS, AGENT_TIMEOUT_SECONDS

logger = logging.getLogger(__name__)


@dataclass
class CommandResult:
    """Result of a command execution."""
    command: str
    return_code: int
    stdout: str
    stderr: str
    timed_out: bool = False
    approved: bool = True  # For user approval tracking


class TerminalService:
    """
    Service for executing terminal commands in a controlled environment.
    
    Features:
    - Command whitelisting
    - Timeout handling
    - Output capture
    - User approval workflow (optional)
    """
    
    def __init__(
        self,
        allowed_commands: list[str] = None,
        require_approval: bool = True,
        approval_callback: Optional[Callable[[str], bool]] = None
    ):
        """
        Initialize the terminal service.
        
        Args:
            allowed_commands: List of allowed command prefixes
            require_approval: Whether to require user approval for commands
            approval_callback: Function to call for approval (returns True/False)
        """
        self.allowed_commands = allowed_commands or ALLOWED_COMMANDS
        self.require_approval = require_approval
        self.approval_callback = approval_callback
        self._pending_approvals: dict[str, asyncio.Future] = {}
    
    def is_command_allowed(self, command: str) -> bool:
        """
        Check if a command is in the allowed list.
        
        Args:
            command: The full command string
            
        Returns:
            True if the command is allowed
        """
        command_parts = command.strip().split()
        if not command_parts:
            return False
        
        base_command = command_parts[0]
        return any(
            base_command == allowed or base_command.endswith(f"/{allowed}")
            for allowed in self.allowed_commands
        )
    
    async def request_approval(self, command: str) -> bool:
        """
        Request user approval for a command.
        
        Args:
            command: The command to approve
            
        Returns:
            True if approved
        """
        if not self.require_approval:
            return True
        
        if self.approval_callback:
            return self.approval_callback(command)
        
        # Default: auto-approve (for POC)
        logger.warning(f"Auto-approving command (POC mode): {command}")
        return True
    
    async def execute(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: Optional[int] = None,
        env: Optional[dict] = None
    ) -> CommandResult:
        """
        Execute a command and return the result.
        
        Args:
            command: The command to execute
            cwd: Working directory for the command
            timeout: Timeout in seconds (default from config)
            env: Additional environment variables
            
        Returns:
            CommandResult with output and status
        """
        # Validate command
        if not self.is_command_allowed(command):
            return CommandResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr=f"Command not allowed: {command}",
                approved=False
            )
        
        # Request approval
        approved = await self.request_approval(command)
        if not approved:
            return CommandResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr="Command not approved by user",
                approved=False
            )
        
        # Prepare environment
        full_env = os.environ.copy()
        if env:
            full_env.update(env)
        
        # Execute command
        timeout = timeout or AGENT_TIMEOUT_SECONDS
        
        try:
            logger.info(f"Executing command: {command}")
            logger.info(f"Working directory: {cwd or os.getcwd()}")
            
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=cwd,
                env=full_env
            )
            
            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(),
                    timeout=timeout
                )
                
                return CommandResult(
                    command=command,
                    return_code=process.returncode,
                    stdout=stdout.decode('utf-8', errors='replace'),
                    stderr=stderr.decode('utf-8', errors='replace'),
                    timed_out=False
                )
                
            except asyncio.TimeoutError:
                process.kill()
                await process.wait()
                
                return CommandResult(
                    command=command,
                    return_code=-1,
                    stdout="",
                    stderr=f"Command timed out after {timeout} seconds",
                    timed_out=True
                )
                
        except Exception as e:
            logger.error(f"Command execution error: {e}")
            return CommandResult(
                command=command,
                return_code=-1,
                stdout="",
                stderr=str(e)
            )
    
    async def execute_maven(
        self,
        goals: str,
        project_dir: str,
        **kwargs
    ) -> CommandResult:
        """
        Execute a Maven command.
        
        Args:
            goals: Maven goals (e.g., "clean compile", "test")
            project_dir: Path to the Maven project
            **kwargs: Additional arguments for execute()
            
        Returns:
            CommandResult
        """
        command = f"mvn {goals}"
        return await self.execute(command, cwd=project_dir, **kwargs)
    
    async def execute_dotnet(
        self,
        command: str,
        project_dir: str,
        **kwargs
    ) -> CommandResult:
        """
        Execute a .NET CLI command.
        
        Args:
            command: Dotnet command (e.g., "build", "run")
            project_dir: Path to the .NET project
            **kwargs: Additional arguments for execute()
            
        Returns:
            CommandResult
        """
        full_command = f"dotnet {command}"
        return await self.execute(full_command, cwd=project_dir, **kwargs)
    
    async def run_java_app(
        self,
        project_dir: str,
        port: int = 8080,
        **kwargs
    ) -> CommandResult:
        """
        Run a Spring Boot application.
        
        Args:
            project_dir: Path to the Maven project
            port: Port to run on
            **kwargs: Additional arguments for execute()
            
        Returns:
            CommandResult
        """
        command = f"mvn spring-boot:run -Dspring-boot.run.arguments=--server.port={port}"
        return await self.execute(command, cwd=project_dir, **kwargs)
