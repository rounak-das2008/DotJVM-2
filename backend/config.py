"""
Configuration settings for the .NET to Java Migrator Agent.
Uses GCP Application Default Credentials for Vertex AI.
"""

import os
from pathlib import Path

# GCP Configuration
GCP_PROJECT_ID = "genai-hackathon-25"
GCP_LOCATION = "us-central1"

# LLM Configuration
LLM_MODEL = "gemini-2.5-pro"
LLM_MAX_TOKENS = 8192
LLM_TEMPERATURE = 0.2  # Lower temperature for more consistent code generation

# Project Paths
BASE_DIR = Path(__file__).parent.parent
BACKEND_DIR = BASE_DIR / "backend"
KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge-base"
OUTPUT_DIR = BASE_DIR / "output"

# Ensure directories exist
KNOWLEDGE_BASE_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Knowledge Base Configuration
KNOWLEDGE_BASE_FILE = KNOWLEDGE_BASE_DIR / "patterns.json"

# Terminal Service Configuration
ALLOWED_COMMANDS = [
    "dotnet",
    "mvn",
    "java",
    "javac",
    "ls",
    "dir",
    "cat",
    "type",
    "pwd",
]

# Agent Configuration
AGENT_MAX_ITERATIONS = 10  # Max iterations for validator agent fix loop
AGENT_TIMEOUT_SECONDS = 300  # 5 minutes timeout per agent operation

# API Configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
]
