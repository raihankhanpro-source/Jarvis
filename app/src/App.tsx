import { useState, useEffect, useRef } from 'react'
import { 
  Terminal, 
  Activity, 
  Cpu, 
  HardDrive, 
  Wifi, 
  Bot, 
  Send,
  Power,
  Monitor,
  Folder,
  Globe,
  Mic,
  Settings,
  Play,
  Square,
  RefreshCw,
  CheckCircle,
  XCircle,
  Clock,
  Command
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea } from '@/components/ui/scroll-area'
import { Separator } from '@/components/ui/separator'
import { Switch } from '@/components/ui/switch'
import { toast } from 'sonner'
import './App.css'

// Types
interface Agent {
  agent_id: string
  status: 'online' | 'offline' | 'busy'
  capabilities: string[]
  last_seen: string
}

interface Task {
  task_id: string
  command: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  result?: string
  error?: string
  timestamp: string
}

interface SystemStats {
  cpu: number
  memory: number
  agents: number
  tasks: number
}

function App() {
  // State
  const [connected, setConnected] = useState(false)
  const [agents, setAgents] = useState<Agent[]>([])
  const [tasks, setTasks] = useState<Task[]>([])
  const [command, setCommand] = useState('')
  const [logs, setLogs] = useState<string[]>([])
  const [stats, setStats] = useState<SystemStats>({ cpu: 0, memory: 0, agents: 0, tasks: 0 })
  const [voiceEnabled, setVoiceEnabled] = useState(false)
  const [brainUrl, setBrainUrl] = useState('ws://localhost:8000')
  
  const wsRef = useRef<WebSocket | null>(null)
  const logsEndRef = useRef<HTMLDivElement>(null)

  // Connect to WebSocket
  useEffect(() => {
    connectWebSocket()
    return () => {
      wsRef.current?.close()
    }
  }, [brainUrl])

  // Auto-scroll logs
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const connectWebSocket = () => {
    const wsUrl = `${brainUrl}/ws/dashboard`
    
    try {
      const ws = new WebSocket(wsUrl)
      
      ws.onopen = () => {
        setConnected(true)
        addLog('✅ Connected to JARVIS Brain')
        toast.success('Connected to JARVIS Brain')
      }
      
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data)
        handleWebSocketMessage(data)
      }
      
      ws.onclose = () => {
        setConnected(false)
        addLog('❌ Disconnected from JARVIS Brain')
        toast.error('Disconnected from JARVIS Brain')
      }
      
      ws.onerror = () => {
        addLog('⚠️ WebSocket error')
        toast.error('Connection error')
      }
      
      wsRef.current = ws
    } catch (error) {
      toast.error('Failed to connect')
    }
  }

  const handleWebSocketMessage = (data: any) => {
    switch (data.type) {
      case 'status':
        setStats(prev => ({
          ...prev,
          agents: data.agents?.length || 0
        }))
        break
      case 'agents':
        setAgents(data.agents || [])
        break
      case 'tasks':
        setTasks(data.tasks || [])
        break
      case 'log':
        addLog(data.message)
        break
    }
  }

  const addLog = (message: string) => {
    const timestamp = new Date().toLocaleTimeString()
    setLogs(prev => [...prev.slice(-99), `[${timestamp}] ${message}`])
  }

  const sendCommand = async () => {
    if (!command.trim()) return
    
    try {
      const response = await fetch(`${brainUrl.replace('ws', 'http')}/command`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          command, 
          source: 'web',
          params: {}
        })
      })
      
      const result = await response.json()
      addLog(`📤 Command sent: ${command}`)
      
      if (result.status === 'completed') {
        toast.success('Command executed')
        addLog(`✅ Result: ${result.result}`)
      } else {
        toast.error('Command failed')
        addLog(`❌ Error: ${result.error}`)
      }
      
      setCommand('')
    } catch (error) {
      toast.error('Failed to send command')
      addLog(`❌ Failed to send: ${command}`)
    }
  }

  const executeQuickCommand = (cmd: string) => {
    setCommand(cmd)
    setTimeout(() => sendCommand(), 100)
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 font-sans">
      {/* Header */}
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="relative">
                <Bot className="w-8 h-8 text-cyan-400" />
                <span className={`absolute -top-1 -right-1 w-3 h-3 rounded-full ${connected ? 'bg-green-500 animate-pulse' : 'bg-red-500'}`} />
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
                  JARVIS
                </h1>
                <p className="text-xs text-slate-400">Just A Rather Very Intelligent System</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="flex items-center gap-2 text-sm text-slate-400">
                <Wifi className={`w-4 h-4 ${connected ? 'text-green-400' : 'text-red-400'}`} />
                <span>{connected ? 'Connected' : 'Offline'}</span>
              </div>
              <Button variant="outline" size="sm" onClick={connectWebSocket}>
                <RefreshCw className="w-4 h-4 mr-2" />
                Reconnect
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-6">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
          <Card className="bg-slate-900 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">Agents Online</p>
                  <p className="text-2xl font-bold text-cyan-400">{stats.agents}</p>
                </div>
                <Bot className="w-8 h-8 text-slate-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">Tasks Today</p>
                  <p className="text-2xl font-bold text-emerald-400">{tasks.length}</p>
                </div>
                <CheckCircle className="w-8 h-8 text-slate-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">CPU Usage</p>
                  <p className="text-2xl font-bold text-amber-400">{stats.cpu}%</p>
                </div>
                <Cpu className="w-8 h-8 text-slate-600" />
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-slate-900 border-slate-800">
            <CardContent className="p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">Memory</p>
                  <p className="text-2xl font-bold text-purple-400">{stats.memory}%</p>
                </div>
                <HardDrive className="w-8 h-8 text-slate-600" />
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Panel - Command Center */}
          <div className="lg:col-span-2 space-y-4">
            <Tabs defaultValue="terminal" className="w-full">
              <TabsList className="bg-slate-900 border border-slate-800">
                <TabsTrigger value="terminal" className="data-[state=active]:bg-slate-800">
                  <Terminal className="w-4 h-4 mr-2" />
                  Terminal
                </TabsTrigger>
                <TabsTrigger value="agents" className="data-[state=active]:bg-slate-800">
                  <Monitor className="w-4 h-4 mr-2" />
                  Agents
                </TabsTrigger>
                <TabsTrigger value="tasks" className="data-[state=active]:bg-slate-800">
                  <Activity className="w-4 h-4 mr-2" />
                  Tasks
                </TabsTrigger>
              </TabsList>
              
              <TabsContent value="terminal" className="mt-4">
                <Card className="bg-slate-900 border-slate-800">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium text-slate-400 flex items-center gap-2">
                      <Command className="w-4 h-4" />
                      Command Center
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {/* Quick Commands */}
                    <div className="flex flex-wrap gap-2 mb-4">
                      <Badge 
                        variant="secondary" 
                        className="cursor-pointer hover:bg-cyan-900/50"
                        onClick={() => executeQuickCommand('open chrome')}
                      >
                        <Globe className="w-3 h-3 mr-1" />
                        Open Chrome
                      </Badge>
                      <Badge 
                        variant="secondary" 
                        className="cursor-pointer hover:bg-cyan-900/50"
                        onClick={() => executeQuickCommand('screenshot')}
                      >
                        <Monitor className="w-3 h-3 mr-1" />
                        Screenshot
                      </Badge>
                      <Badge 
                        variant="secondary" 
                        className="cursor-pointer hover:bg-cyan-900/50"
                        onClick={() => executeQuickCommand('system info')}
                      >
                        <Activity className="w-3 h-3 mr-1" />
                        System Info
                      </Badge>
                      <Badge 
                        variant="secondary" 
                        className="cursor-pointer hover:bg-cyan-900/50"
                        onClick={() => executeQuickCommand('list files')}
                      >
                        <Folder className="w-3 h-3 mr-1" />
                        List Files
                      </Badge>
                    </div>
                    
                    {/* Command Input */}
                    <div className="flex gap-2">
                      <Input
                        placeholder="Enter command... (e.g., 'open chrome', 'search weather')"
                        value={command}
                        onChange={(e) => setCommand(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && sendCommand()}
                        className="bg-slate-950 border-slate-700 text-slate-100 placeholder:text-slate-600"
                      />
                      <Button onClick={sendCommand} className="bg-cyan-600 hover:bg-cyan-700">
                        <Send className="w-4 h-4" />
                      </Button>
                    </div>
                  </CardContent>
                </Card>
                
                {/* Logs */}
                <Card className="bg-slate-900 border-slate-800 mt-4">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm font-medium text-slate-400 flex items-center gap-2">
                      <Terminal className="w-4 h-4" />
                      System Logs
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ScrollArea className="h-64 w-full rounded-md bg-slate-950 p-4 font-mono text-sm">
                      {logs.length === 0 ? (
                        <p className="text-slate-600">No logs yet...</p>
                      ) : (
                        logs.map((log, i) => (
                          <div key={i} className="text-slate-300 mb-1">
                            {log}
                          </div>
                        ))
                      )}
                      <div ref={logsEndRef} />
                    </ScrollArea>
                  </CardContent>
                </Card>
              </TabsContent>
              
              <TabsContent value="agents" className="mt-4">
                <Card className="bg-slate-900 border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-lg">Connected Agents</CardTitle>
                  </CardHeader>
                  <CardContent>
                    {agents.length === 0 ? (
                      <div className="text-center py-8 text-slate-500">
                        <Bot className="w-12 h-12 mx-auto mb-4 opacity-50" />
                        <p>No agents connected</p>
                        <p className="text-sm">Start your PC agent to connect</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {agents.map((agent) => (
                          <div 
                            key={agent.agent_id} 
                            className="flex items-center justify-between p-3 rounded-lg bg-slate-950 border border-slate-800"
                          >
                            <div className="flex items-center gap-3">
                              <div className={`w-3 h-3 rounded-full ${
                                agent.status === 'online' ? 'bg-green-500' : 
                                agent.status === 'busy' ? 'bg-amber-500' : 'bg-red-500'
                              }`} />
                              <div>
                                <p className="font-medium">{agent.agent_id}</p>
                                <p className="text-xs text-slate-500">
                                  {agent.capabilities?.join(', ')}
                                </p>
                              </div>
                            </div>
                            <Badge variant={agent.status === 'online' ? 'default' : 'secondary'}>
                              {agent.status}
                            </Badge>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
              
              <TabsContent value="tasks" className="mt-4">
                <Card className="bg-slate-900 border-slate-800">
                  <CardHeader>
                    <CardTitle className="text-lg">Recent Tasks</CardTitle>
                  </CardHeader>
                  <CardContent>
                    {tasks.length === 0 ? (
                      <div className="text-center py-8 text-slate-500">
                        <Clock className="w-12 h-12 mx-auto mb-4 opacity-50" />
                        <p>No tasks yet</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {tasks.map((task) => (
                          <div 
                            key={task.task_id} 
                            className="p-3 rounded-lg bg-slate-950 border border-slate-800"
                          >
                            <div className="flex items-center justify-between mb-2">
                              <span className="font-mono text-xs text-slate-500">{task.task_id}</span>
                              <Badge 
                                variant={
                                  task.status === 'completed' ? 'default' :
                                  task.status === 'failed' ? 'destructive' :
                                  task.status === 'running' ? 'secondary' : 'outline'
                                }
                              >
                                {task.status}
                              </Badge>
                            </div>
                            <p className="text-sm mb-1">{task.command}</p>
                            {task.result && (
                              <p className="text-xs text-green-400">{task.result}</p>
                            )}
                            {task.error && (
                              <p className="text-xs text-red-400">{task.error}</p>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>

          {/* Right Panel - Controls */}
          <div className="space-y-4">
            {/* Connection Settings */}
            <Card className="bg-slate-900 border-slate-800">
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <Settings className="w-5 h-5" />
                  Settings
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <label className="text-sm text-slate-400 mb-2 block">Brain URL</label>
                  <Input
                    value={brainUrl}
                    onChange={(e) => setBrainUrl(e.target.value)}
                    className="bg-slate-950 border-slate-700 text-slate-100"
                  />
                </div>
                
                <Separator className="bg-slate-800" />
                
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Mic className="w-4 h-4 text-slate-400" />
                    <span className="text-sm">Voice Control</span>
                  </div>
                  <Switch 
                    checked={voiceEnabled} 
                    onCheckedChange={setVoiceEnabled}
                  />
                </div>
                
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Power className="w-4 h-4 text-slate-400" />
                    <span className="text-sm">Auto-reconnect</span>
                  </div>
                  <Switch defaultChecked />
                </div>
              </CardContent>
            </Card>

            {/* Quick Actions */}
            <Card className="bg-slate-900 border-slate-800">
              <CardHeader>
                <CardTitle className="text-lg">Quick Actions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2">
                <Button 
                  variant="outline" 
                  className="w-full justify-start"
                  onClick={() => executeQuickCommand('open notepad')}
                >
                  <Play className="w-4 h-4 mr-2" />
                  Open Notepad
                </Button>
                <Button 
                  variant="outline" 
                  className="w-full justify-start"
                  onClick={() => executeQuickCommand('open calculator')}
                >
                  <Play className="w-4 h-4 mr-2" />
                  Open Calculator
                </Button>
                <Button 
                  variant="outline" 
                  className="w-full justify-start"
                  onClick={() => executeQuickCommand('browse google.com')}
                >
                  <Globe className="w-4 h-4 mr-2" />
                  Open Google
                </Button>
                <Button 
                  variant="outline" 
                  className="w-full justify-start text-red-400 hover:text-red-300"
                  onClick={() => executeQuickCommand('close chrome')}
                >
                  <Square className="w-4 h-4 mr-2" />
                  Close Chrome
                </Button>
              </CardContent>
            </Card>

            {/* Status */}
            <Card className="bg-slate-900 border-slate-800">
              <CardHeader>
                <CardTitle className="text-lg">System Status</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">WebSocket</span>
                    {connected ? (
                      <CheckCircle className="w-5 h-5 text-green-500" />
                    ) : (
                      <XCircle className="w-5 h-5 text-red-500" />
                    )}
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Telegram Bot</span>
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Voice Interface</span>
                    <Badge variant={voiceEnabled ? 'default' : 'secondary'}>
                      {voiceEnabled ? 'Active' : 'Idle'}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-slate-400">Scheduler</span>
                    <CheckCircle className="w-5 h-5 text-green-500" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App
