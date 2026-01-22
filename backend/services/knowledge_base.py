"""
Knowledge Base for storing and retrieving error→fix patterns.
This is the learning memory that makes the agent improve over time.
"""

import json
import os
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime
import logging

from config import KNOWLEDGE_BASE_FILE

logger = logging.getLogger(__name__)


@dataclass
class ErrorPattern:
    """Represents a learned error→fix pattern."""
    id: str
    error_signature: str  # Unique identifier for the error type
    error_message: str    # Full error message
    context: str          # Context (e.g., "Spring Boot migration", "Maven compile")
    root_cause: str       # Explanation of the root cause
    solution: str         # Description of the fix
    code_before: Optional[str] = None  # Code that caused the error
    code_after: Optional[str] = None   # Fixed code
    success_count: int = 1            # How many times this fix worked
    failure_count: int = 0            # How many times it failed
    created_at: str = None
    updated_at: str = None
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
        self.updated_at = datetime.now().isoformat()


@dataclass
class MigrationPattern:
    """Represents a .NET → Java code pattern mapping."""
    id: str
    dotnet_pattern: str       # .NET/C# pattern description
    java_equivalent: str      # Java/Spring equivalent
    example_before: str       # C# code example
    example_after: str        # Java code example
    category: str             # Category (e.g., "DI", "async", "LINQ")
    notes: Optional[str] = None


class KnowledgeBase:
    """
    Persistent knowledge base for learned patterns.
    
    Features:
    - Store error→fix patterns
    - Store migration patterns
    - Search for similar errors
    - Track success/failure rates
    - Persist to JSON file
    """
    
    def __init__(self, file_path: str = None):
        """
        Initialize the knowledge base.
        
        Args:
            file_path: Path to the JSON storage file
        """
        self.file_path = file_path or str(KNOWLEDGE_BASE_FILE)
        self.error_patterns: Dict[str, ErrorPattern] = {}
        self.migration_patterns: Dict[str, MigrationPattern] = {}
        self._load()
    
    def _load(self):
        """Load patterns from file."""
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r') as f:
                    data = json.load(f)
                
                # Load error patterns
                for item in data.get('error_patterns', []):
                    pattern = ErrorPattern(**item)
                    self.error_patterns[pattern.id] = pattern
                
                # Load migration patterns
                for item in data.get('migration_patterns', []):
                    pattern = MigrationPattern(**item)
                    self.migration_patterns[pattern.id] = pattern
                
                logger.info(f"Loaded {len(self.error_patterns)} error patterns, "
                           f"{len(self.migration_patterns)} migration patterns")
                
            except Exception as e:
                logger.error(f"Failed to load knowledge base: {e}")
        else:
            logger.info("No existing knowledge base found, starting fresh")
            self._initialize_default_patterns()
    
    def _save(self):
        """Save patterns to file."""
        try:
            os.makedirs(os.path.dirname(self.file_path), exist_ok=True)
            
            data = {
                'error_patterns': [asdict(p) for p in self.error_patterns.values()],
                'migration_patterns': [asdict(p) for p in self.migration_patterns.values()]
            }
            
            with open(self.file_path, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.info(f"Saved knowledge base to {self.file_path}")
            
        except Exception as e:
            logger.error(f"Failed to save knowledge base: {e}")
    
    def _initialize_default_patterns(self):
        """Initialize with common known patterns."""
        # Add some common .NET → Java patterns
        default_migration_patterns = [
            MigrationPattern(
                id="pattern_001",
                dotnet_pattern="[HttpGet] attribute on controller methods",
                java_equivalent="@GetMapping annotation",
                example_before='[HttpGet("api/items")]',
                example_after='@GetMapping("/api/items")',
                category="controllers"
            ),
            MigrationPattern(
                id="pattern_002",
                dotnet_pattern="IActionResult return type",
                java_equivalent="ResponseEntity<T>",
                example_before="public IActionResult GetItem(int id)",
                example_after="public ResponseEntity<Item> getItem(@PathVariable int id)",
                category="controllers"
            ),
            MigrationPattern(
                id="pattern_003",
                dotnet_pattern="Dependency Injection via constructor",
                java_equivalent="@Autowired or constructor injection",
                example_before="public MyController(IMyService service)",
                example_after="public MyController(MyService service)  // with @Service on MyService",
                category="di"
            ),
            MigrationPattern(
                id="pattern_004",
                dotnet_pattern="async/await pattern",
                java_equivalent="CompletableFuture or reactive types",
                example_before="public async Task<Item> GetItemAsync()",
                example_after="public CompletableFuture<Item> getItemAsync()",
                category="async"
            ),
            MigrationPattern(
                id="pattern_005",
                dotnet_pattern="LINQ .Where() and .Select()",
                java_equivalent="Stream API .filter() and .map()",
                example_before="items.Where(x => x.Active).Select(x => x.Name)",
                example_after="items.stream().filter(x -> x.isActive()).map(Item::getName)",
                category="linq"
            ),
        ]
        
        for pattern in default_migration_patterns:
            self.migration_patterns[pattern.id] = pattern
        
        self._save()
    
    def get_pattern_count(self) -> int:
        """Get total number of patterns."""
        return len(self.error_patterns) + len(self.migration_patterns)
    
    def add_error_pattern(
        self,
        error_signature: str,
        error_message: str,
        context: str,
        root_cause: str,
        solution: str,
        code_before: str = None,
        code_after: str = None
    ) -> ErrorPattern:
        """
        Add a new error pattern to the knowledge base.
        
        Args:
            error_signature: Unique identifier for error type
            error_message: Full error message
            context: Context description
            root_cause: Root cause explanation
            solution: Solution description
            code_before: Original code
            code_after: Fixed code
            
        Returns:
            The created ErrorPattern
        """
        pattern_id = f"error_{len(self.error_patterns) + 1:04d}"
        
        pattern = ErrorPattern(
            id=pattern_id,
            error_signature=error_signature,
            error_message=error_message,
            context=context,
            root_cause=root_cause,
            solution=solution,
            code_before=code_before,
            code_after=code_after
        )
        
        self.error_patterns[pattern_id] = pattern
        self._save()
        
        logger.info(f"Added new error pattern: {pattern_id}")
        return pattern
    
    def find_similar_error(
        self,
        error_message: str,
        context: str = None
    ) -> Optional[ErrorPattern]:
        """
        Find a similar error pattern in the knowledge base.
        
        Uses simple keyword matching for POC.
        In production, this would use semantic similarity.
        
        Args:
            error_message: The error message to match
            context: Optional context for better matching
            
        Returns:
            The most similar ErrorPattern, or None
        """
        if not self.error_patterns:
            return None
        
        # Simple keyword matching for POC
        error_lower = error_message.lower()
        best_match = None
        best_score = 0
        
        for pattern in self.error_patterns.values():
            score = 0
            
            # Check signature match
            if pattern.error_signature.lower() in error_lower:
                score += 10
            
            # Check keyword overlap
            pattern_words = set(pattern.error_message.lower().split())
            error_words = set(error_lower.split())
            overlap = len(pattern_words & error_words)
            score += overlap
            
            # Context match bonus
            if context and pattern.context.lower() in context.lower():
                score += 5
            
            # Success rate bonus
            if pattern.success_count > pattern.failure_count:
                score += 2
            
            if score > best_score:
                best_score = score
                best_match = pattern
        
        # Require minimum score
        if best_score >= 5:
            logger.info(f"Found similar error pattern: {best_match.id} (score: {best_score})")
            return best_match
        
        return None
    
    def record_success(self, pattern_id: str):
        """Record that a pattern's fix was successful."""
        if pattern_id in self.error_patterns:
            self.error_patterns[pattern_id].success_count += 1
            self.error_patterns[pattern_id].updated_at = datetime.now().isoformat()
            self._save()
    
    def record_failure(self, pattern_id: str):
        """Record that a pattern's fix failed."""
        if pattern_id in self.error_patterns:
            self.error_patterns[pattern_id].failure_count += 1
            self.error_patterns[pattern_id].updated_at = datetime.now().isoformat()
            self._save()
    
    def get_migration_patterns(self, category: str = None) -> List[MigrationPattern]:
        """
        Get migration patterns, optionally filtered by category.
        
        Args:
            category: Optional category filter
            
        Returns:
            List of MigrationPattern objects
        """
        if category:
            return [p for p in self.migration_patterns.values() 
                    if p.category.lower() == category.lower()]
        return list(self.migration_patterns.values())
    
    def get_all_patterns(self) -> Dict[str, Any]:
        """Get all patterns as a dictionary."""
        return {
            'error_patterns': [asdict(p) for p in self.error_patterns.values()],
            'migration_patterns': [asdict(p) for p in self.migration_patterns.values()]
        }
