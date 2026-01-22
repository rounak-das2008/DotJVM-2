# .NET to Java Migrator Agent

An AI-powered tool for migrating .NET/C# projects to Java/Spring Boot using a multi-agent architecture.

## 🚀 Features

- **Multi-Agent Architecture**: Specialized agents for analysis, planning, migration, validation, and assistance
- **Intelligent Code Translation**: Uses Gemini 2.5 Pro to translate C# → Java
- **Learning Memory**: Stores error→fix patterns to improve over time
- **Iterative Fixing**: Automatically builds, detects errors, and fixes them
- **Web Interface**: Modern dashboard with real-time progress tracking
- **Chat Assistant**: Post-migration support and code modifications

## 📋 Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **GCP Account** with Vertex AI enabled
- **GCP Application Default Credentials** configured
- **Java 17+** and **Maven** (for building migrated projects)
- **.NET 8 SDK** (optional, for running the sample project)

## 🛠️ Quick Start

### 1. Clone and Setup

```bash
cd "DotNET to Java2"
```

### 2. Configure GCP

Ensure your GCP project ID is set in `backend/config.py`:

```python
GCP_PROJECT_ID = "your-gcp-project-id"
GCP_LOCATION = "us-central1"  # or your preferred region
```

### 3. Start the Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload --port 8000
```

### 4. Start the Frontend

```bash
cd frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

### 5. Open the Web Interface

Navigate to `http://localhost:5173`

## 🎯 Usage

### Web Interface

1. Enter the path to your .NET project
2. (Optional) Specify output path for the Java project
3. Click "Start Migration"
4. Watch the agents progress through the migration
5. Use the chat interface for questions or modifications

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/analyze` | POST | Analyze .NET project |
| `/api/migrate` | POST | Start migration |
| `/api/chat` | POST | Chat with assistant |
| `/api/patterns` | GET | View learned patterns |
| `/ws/logs` | WebSocket | Real-time log streaming |

### Example API Call

```bash
# Analyze a project
curl -X POST http://localhost:8000/api/analyze \
  -H "Content-Type: application/json" \
  -d '{"dotnet_project_path": "/path/to/dotnet/project"}'

# Start migration
curl -X POST http://localhost:8000/api/migrate \
  -H "Content-Type: application/json" \
  -d '{"dotnet_project_path": "/path/to/dotnet/project", "output_path": "/path/to/output"}'
```

## 🤖 Agent Architecture

```
┌─────────────┐   ┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│  Analyzer   │ → │  Architect  │ → │  Migrator   │ → │  Validator  │
│   Agent     │   │   Agent     │   │   Agent     │   │   Agent     │
└─────────────┘   └─────────────┘   └─────────────┘   └─────────────┘
                                                            ↓
                                                    ┌─────────────┐
                                                    │  Assistant  │
                                                    │   Agent     │
                                                    └─────────────┘
```

### Agent Responsibilities

| Agent | Purpose |
|-------|---------|
| **Analyzer** | Parses .NET project, extracts controllers, services, models |
| **Architect** | Creates migration plan, maps dependencies, designs structure |
| **Migrator** | Translates C# → Java using LLM, creates project files |
| **Validator** | Compiles, fixes errors, iterates until build succeeds |
| **Assistant** | Chat interface for questions and modifications |

## 📁 Project Structure

```
DotNET to Java2/
├── backend/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Configuration
│   ├── agents/
│   │   ├── analyzer_agent.py   # .NET project analysis
│   │   ├── architect_agent.py  # Migration planning
│   │   ├── migrator_agent.py   # Code translation
│   │   ├── validator_agent.py  # Build/fix loop
│   │   └── assistant_agent.py  # Chat support
│   ├── services/
│   │   ├── llm_service.py      # Vertex AI integration
│   │   ├── terminal_service.py # Command execution
│   │   └── knowledge_base.py   # Learning memory
│   └── models/
│       ├── project.py          # Analysis models
│       └── migration.py        # Migration state models
├── frontend/
│   ├── src/
│   │   ├── App.tsx             # Main React component
│   │   └── index.css           # Styles
│   └── package.json
├── sample-dotnet-project/      # Test project
│   ├── Controllers/
│   ├── Services/
│   ├── Models/
│   └── Program.cs
├── knowledge-base/             # Learned patterns (auto-created)
└── output/                     # Migrated projects (auto-created)
```

## 🧪 Testing with Sample Project

The included sample .NET project has:
- Product Controller with CRUD endpoints
- Weather Controller with GET endpoints
- Service layer with interfaces
- DTO models

To test migration:

```bash
# In the web interface, enter:
/path/to/DotNET to Java2/sample-dotnet-project
```

## 🔧 Running the Migrated Java Project

After migration, run the Java project:

```bash
cd output/sampleapi  # or your project name

# Compile
mvn clean compile

# Run
mvn spring-boot:run
```

The application will start on `http://localhost:8080`

## 🧠 Knowledge Base

The tool learns from successful fixes:

- Error patterns are stored in `knowledge-base/patterns.json`
- Similar errors are matched using signature similarity
- Success/failure rates are tracked
- Future migrations benefit from past fixes

## ⚠️ Limitations (POC)

- Designed for simple ASP.NET Core Web APIs
- No database migration (EF Core → JPA)
- No authentication migration
- No SignalR/WebSocket support
- Limited async/await translation
- No microservices support

## 🔮 Future Enhancements

- [ ] Database migration (Entity Framework → JPA)
- [ ] Authentication (Identity → Spring Security)
- [ ] Test migration (xUnit → JUnit)
- [ ] Docker compose generation
- [ ] CI/CD pipeline templates
- [ ] More sophisticated error matching (embeddings)

## 📝 License

MIT License
