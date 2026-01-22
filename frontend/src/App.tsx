import { useState, useEffect, useRef } from 'react'

// Types
interface AgentState {
    name: string
    status: 'idle' | 'running' | 'completed' | 'failed'
    progress: number
    currentTask: string
}

interface LogEntry {
    timestamp: string
    message: string
    level: 'info' | 'success' | 'warning' | 'error'
}

interface ChatMessage {
    role: 'user' | 'assistant'
    content: string
}

interface MigrationState {
    status: 'idle' | 'running' | 'completed' | 'failed'
    phase: string
    agents: AgentState[]
    logs: LogEntry[]
}

// API Service
const api = {
    async analyze(projectPath: string) {
        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ dotnet_project_path: projectPath }),
        })
        return response.json()
    },

    async migrate(projectPath: string, outputPath?: string) {
        const response = await fetch('/api/migrate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                dotnet_project_path: projectPath,
                output_path: outputPath
            }),
        })
        return response.json()
    },

    async chat(message: string, contextPath?: string) {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message, context_path: contextPath }),
        })
        return response.json()
    },

    async healthCheck() {
        const response = await fetch('/api/health')
        return response.json()
    },
}

// Main App Component
function App() {
    const [projectPath, setProjectPath] = useState('')
    const [outputPath, setOutputPath] = useState('')
    const [isConnected, setIsConnected] = useState(false)
    const [migrationState, setMigrationState] = useState<MigrationState>({
        status: 'idle',
        phase: 'Ready',
        agents: [
            { name: 'Analyzer', status: 'idle', progress: 0, currentTask: 'Waiting...' },
            { name: 'Architect', status: 'idle', progress: 0, currentTask: 'Waiting...' },
            { name: 'Migrator', status: 'idle', progress: 0, currentTask: 'Waiting...' },
            { name: 'Validator', status: 'idle', progress: 0, currentTask: 'Waiting...' },
            { name: 'Assistant', status: 'idle', progress: 0, currentTask: 'Ready for chat' },
        ],
        logs: [],
    })
    const [chatMessages, setChatMessages] = useState<ChatMessage[]>([
        { role: 'assistant', content: 'Hello! I\'m your migration assistant. You can ask me questions about your project or request modifications after migration is complete.' }
    ])
    const [chatInput, setChatInput] = useState('')
    const [isLoading, setIsLoading] = useState(false)
    const [isChatOpen, setIsChatOpen] = useState(true)

    const logViewerRef = useRef<HTMLDivElement>(null)
    const chatMessagesRef = useRef<HTMLDivElement>(null)

    // Check backend health on mount
    useEffect(() => {
        const checkHealth = async () => {
            try {
                await api.healthCheck()
                setIsConnected(true)
            } catch {
                setIsConnected(false)
            }
        }
        checkHealth()
        const interval = setInterval(checkHealth, 10000)
        return () => clearInterval(interval)
    }, [])

    // Auto-scroll logs
    useEffect(() => {
        if (logViewerRef.current) {
            logViewerRef.current.scrollTop = logViewerRef.current.scrollHeight
        }
    }, [migrationState.logs])

    // Auto-scroll chat
    useEffect(() => {
        if (chatMessagesRef.current) {
            chatMessagesRef.current.scrollTop = chatMessagesRef.current.scrollHeight
        }
    }, [chatMessages])

    const addLog = (message: string, level: LogEntry['level'] = 'info') => {
        const timestamp = new Date().toLocaleTimeString()
        setMigrationState(prev => ({
            ...prev,
            logs: [...prev.logs, { timestamp, message, level }]
        }))
    }

    const updateAgent = (name: string, updates: Partial<AgentState>) => {
        setMigrationState(prev => ({
            ...prev,
            agents: prev.agents.map(agent =>
                agent.name === name ? { ...agent, ...updates } : agent
            )
        }))
    }

    const handleStartMigration = async () => {
        if (!projectPath.trim()) {
            addLog('Please enter a project path', 'error')
            return
        }

        setIsLoading(true)
        setMigrationState(prev => ({ ...prev, status: 'running', phase: 'Starting' }))
        addLog('Starting migration process...', 'info')

        try {
            // Update UI to show agents starting
            updateAgent('Analyzer', { status: 'running', currentTask: 'Parsing project' })
            addLog('Analyzer: Scanning .NET project structure...', 'info')

            setMigrationState(prev => ({ ...prev, phase: 'Analyzing' }))

            // Call the migrate API which now runs the full pipeline
            addLog('Starting full migration pipeline (this may take a few minutes)...', 'info')
            updateAgent('Architect', { status: 'running', currentTask: 'Creating plan' })
            updateAgent('Migrator', { status: 'running', currentTask: 'Translating code' })

            const migrationResult = await api.migrate(projectPath, outputPath || undefined)

            if (migrationResult.status === 'completed') {
                // Update all agents to completed
                updateAgent('Analyzer', { status: 'completed', progress: 100, currentTask: 'Complete' })
                updateAgent('Architect', { status: 'completed', progress: 100, currentTask: 'Complete' })
                updateAgent('Migrator', { status: 'completed', progress: 100, currentTask: 'Complete' })

                // Log analysis results
                if (migrationResult.analysis) {
                    addLog(`Analysis: ${migrationResult.analysis.project_name} (${migrationResult.analysis.project_type})`, 'success')
                    addLog(`Found ${migrationResult.analysis.controllers} controllers`, 'info')
                    addLog(`Found ${migrationResult.analysis.services} services`, 'info')
                    addLog(`Found ${migrationResult.analysis.models} models`, 'info')
                }

                // Log migration results
                if (migrationResult.migration) {
                    addLog(`Migration: ${migrationResult.migration.status}`, 'success')
                    addLog(`Output: ${migrationResult.output_path}`, 'info')
                    if (migrationResult.migration.created_files) {
                        addLog(`Created ${migrationResult.migration.created_files.length} files`, 'success')
                    }
                    if (migrationResult.migration.errors?.length > 0) {
                        migrationResult.migration.errors.forEach((err: string) => addLog(`Warning: ${err}`, 'warning'))
                    }
                }

                // Log validation results
                if (migrationResult.validation) {
                    updateAgent('Validator', { status: 'completed', progress: 100, currentTask: 'Complete' })
                    addLog(`Validation: ${migrationResult.validation.status}`, migrationResult.validation.status === 'success' ? 'success' : 'warning')
                    if (migrationResult.validation.iterations) {
                        addLog(`Fix iterations: ${migrationResult.validation.iterations}`, 'info')
                    }
                }

                addLog('🎉 Migration completed successfully!', 'success')
                setMigrationState(prev => ({ ...prev, status: 'completed', phase: 'Complete' }))

            } else if (migrationResult.detail) {
                throw new Error(migrationResult.detail)
            } else {
                throw new Error('Migration failed with unknown error')
            }

        } catch (error) {
            addLog(`Error: ${error instanceof Error ? error.message : 'Unknown error'}`, 'error')
            setMigrationState(prev => ({ ...prev, status: 'failed', phase: 'Failed' }))
            updateAgent('Analyzer', { status: 'failed', currentTask: 'Failed' })
            updateAgent('Architect', { status: 'failed', currentTask: 'Failed' })
            updateAgent('Migrator', { status: 'failed', currentTask: 'Failed' })
        } finally {
            setIsLoading(false)
        }
    }

    const handleSendChat = async () => {
        if (!chatInput.trim()) return

        const userMessage = chatInput.trim()
        setChatInput('')
        setChatMessages(prev => [...prev, { role: 'user', content: userMessage }])

        try {
            const response = await api.chat(userMessage, outputPath || undefined)
            setChatMessages(prev => [...prev, {
                role: 'assistant',
                content: response.response || 'Sorry, I couldn\'t process that request.'
            }])
        } catch (error) {
            setChatMessages(prev => [...prev, {
                role: 'assistant',
                content: 'Sorry, there was an error processing your request. Please ensure the backend is running.'
            }])
        }
    }

    const handleChatKeyDown = (e: React.KeyboardEvent) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault()
            handleSendChat()
        }
    }

    const getAgentIcon = (name: string) => {
        const icons: Record<string, string> = {
            'Analyzer': '🔍',
            'Architect': '📐',
            'Migrator': '⚙️',
            'Validator': '✅',
            'Assistant': '💬',
        }
        return icons[name] || '🤖'
    }

    return (
        <div className="app">
            {/* Header */}
            <header className="header">
                <h1>.NET to Java Migrator</h1>
                <div className="header-status">
                    <span className={`status-dot ${isConnected ? '' : 'disconnected'}`}
                        style={{ background: isConnected ? 'var(--accent-success)' : 'var(--accent-error)' }} />
                    {isConnected ? 'Backend Connected' : 'Backend Disconnected'}
                </div>
            </header>

            {/* Main Layout */}
            <div className="main-layout">
                {/* Dashboard */}
                <main className="dashboard">
                    {/* Project Input Card */}
                    <div className="card">
                        <div className="card-header">
                            <h2 className="card-title">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M22 19a2 2 0 01-2 2H4a2 2 0 01-2-2V5a2 2 0 012-2h5l2 3h9a2 2 0 012 2z" />
                                </svg>
                                Project Configuration
                            </h2>
                        </div>
                        <div className="project-input">
                            <div className="input-group">
                                <label>.NET Project Path</label>
                                <input
                                    type="text"
                                    placeholder="/path/to/dotnet/project"
                                    value={projectPath}
                                    onChange={(e) => setProjectPath(e.target.value)}
                                    disabled={isLoading}
                                />
                            </div>
                            <div className="input-group">
                                <label>Output Path (Optional)</label>
                                <input
                                    type="text"
                                    placeholder="/path/to/output (default: ./output)"
                                    value={outputPath}
                                    onChange={(e) => setOutputPath(e.target.value)}
                                    disabled={isLoading}
                                />
                            </div>
                            <button
                                className="btn btn-primary"
                                onClick={handleStartMigration}
                                disabled={isLoading || !isConnected}
                            >
                                {isLoading ? (
                                    <>
                                        <span className="spinner" />
                                        Migrating...
                                    </>
                                ) : (
                                    <>
                                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                            <polygon points="5 3 19 12 5 21 5 3" />
                                        </svg>
                                        Start Migration
                                    </>
                                )}
                            </button>
                        </div>
                    </div>

                    {/* Agent Status Card */}
                    <div className="card">
                        <div className="card-header">
                            <h2 className="card-title">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <circle cx="12" cy="12" r="10" />
                                    <polyline points="12 6 12 12 16 14" />
                                </svg>
                                Agent Status — {migrationState.phase}
                            </h2>
                        </div>
                        <div className="agents-grid">
                            {migrationState.agents.map((agent) => (
                                <div key={agent.name} className="agent-card">
                                    <div className="agent-header">
                                        <div className={`agent-icon ${agent.name.toLowerCase()}`}>
                                            {getAgentIcon(agent.name)}
                                        </div>
                                        <div>
                                            <div className="agent-name">{agent.name}</div>
                                            <div className="agent-status">{agent.currentTask}</div>
                                        </div>
                                    </div>
                                    <div className="progress-bar">
                                        <div
                                            className="progress-fill"
                                            style={{ width: `${agent.progress}%` }}
                                        />
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Logs Card */}
                    <div className="card">
                        <div className="card-header">
                            <h2 className="card-title">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
                                    <polyline points="14 2 14 8 20 8" />
                                    <line x1="16" y1="13" x2="8" y2="13" />
                                    <line x1="16" y1="17" x2="8" y2="17" />
                                    <polyline points="10 9 9 9 8 9" />
                                </svg>
                                Migration Logs
                            </h2>
                        </div>
                        <div className="log-viewer" ref={logViewerRef}>
                            {migrationState.logs.length === 0 ? (
                                <div className="log-entry info">Waiting for migration to start...</div>
                            ) : (
                                migrationState.logs.map((log, index) => (
                                    <div key={index} className={`log-entry ${log.level}`}>
                                        <span style={{ color: 'var(--text-muted)' }}>[{log.timestamp}]</span> {log.message}
                                    </div>
                                ))
                            )}
                        </div>
                    </div>
                </main>

                {/* Chat Panel Toggle Button (when closed) */}
                {!isChatOpen && (
                    <button
                        className="chat-toggle-btn"
                        onClick={() => setIsChatOpen(true)}
                        title="Open Chat"
                    >
                        💬
                    </button>
                )}

                {/* Chat Panel */}
                <aside className={`chat-panel ${isChatOpen ? 'open' : 'closed'}`}>
                    <div className="chat-header">
                        <h2>💬 Migration Assistant</h2>
                        <button
                            className="chat-close-btn"
                            onClick={() => setIsChatOpen(false)}
                            title="Close Chat"
                        >
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                <line x1="18" y1="6" x2="6" y2="18" />
                                <line x1="6" y1="6" x2="18" y2="18" />
                            </svg>
                        </button>
                    </div>
                    <div className="chat-messages" ref={chatMessagesRef}>
                        {chatMessages.map((msg, index) => (
                            <div key={index} className={`message ${msg.role}`}>
                                {msg.content}
                            </div>
                        ))}
                    </div>
                    <div className="chat-input-area">
                        <div className="chat-input-wrapper">
                            <textarea
                                className="chat-input"
                                placeholder="Ask about your migration..."
                                value={chatInput}
                                onChange={(e) => setChatInput(e.target.value)}
                                onKeyDown={handleChatKeyDown}
                                rows={1}
                            />
                            <button className="send-btn" onClick={handleSendChat}>
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                                    <line x1="22" y1="2" x2="11" y2="13" />
                                    <polygon points="22 2 15 22 11 13 2 9 22 2" />
                                </svg>
                            </button>
                        </div>
                    </div>
                </aside>
            </div>
        </div>
    )
}

export default App
