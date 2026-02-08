#!/usr/bin/env python3
"""
JARVIS AWS Brain - Central Command Server
24/7 running server that receives commands and dispatches to PC agents
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import redis.asyncio as redis
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import speech_recognition as sr
import pyttsx3
import threading
import queue

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration
TELEGRAM_TOKEN = os.getenv("JARVIS_TELEGRAM_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
REDIS_URL = os.getenv("JARVIS_REDIS_URL", "redis://localhost:6379")
AWS_HOST = os.getenv("JARVIS_HOST", "0.0.0.0")
AWS_PORT = int(os.getenv("JARVIS_PORT", "8000"))

# Global state
class JARVISState:
    def __init__(self):
        self.connected_agents: Dict[str, WebSocket] = {}
        self.command_queue: asyncio.Queue = asyncio.Queue()
        self.task_history: List[Dict] = []
        self.telegram_app: Optional[Application] = None
        self.redis_client: Optional[redis.Redis] = None
        self.voice_enabled = True
        self.voice_queue: queue.Queue = queue.Queue()
        
state = JARVISState()

# Pydantic Models
class CommandRequest(BaseModel):
    command: str
    agent_id: Optional[str] = None
    source: str = "api"  # api, telegram, voice, web
    params: Optional[Dict[str, Any]] = None

class TaskResult(BaseModel):
    task_id: str
    status: str  # pending, running, completed, failed
    result: Optional[str] = None
    error: Optional[str] = None
    timestamp: datetime

class AgentStatus(BaseModel):
    agent_id: str
    status: str  # online, offline, busy
    capabilities: List[str]
    last_seen: datetime

# ============== TELEGRAM BOT ==============

async def telegram_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    welcome_msg = """
🤖 *JARVIS Online*

I'm your personal AI assistant. I can:
• Control your PC (open apps, browse, files)
• Run scheduled tasks
• Send you reports
• Execute voice commands

*Available Commands:*
/status - Check agent status
/cmd <command> - Execute PC command
/schedule <task> <time> - Schedule task
/reports - Get daily reports
/help - Show all commands

What would you like me to do?
    """
    await update.message.reply_text(welcome_msg, parse_mode='Markdown')

async def telegram_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check agent status"""
    agents = list(state.connected_agents.keys())
    if agents:
        status_msg = f"✅ *Online Agents:* {len(agents)}\n"
        for agent_id in agents:
            status_msg += f"  • `{agent_id}`\n"
    else:
        status_msg = "⚠️ *No agents connected*\nYour PC agent is offline."
    await update.message.reply_text(status_msg, parse_mode='Markdown')

async def telegram_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Execute command on PC"""
    if not context.args:
        await update.message.reply_text("❌ Usage: /cmd <command>\nExample: /cmd open chrome")
        return
    
    command = ' '.join(context.args)
    task_id = f"tg_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    # Queue command for PC agent
    await state.command_queue.put({
        "task_id": task_id,
        "command": command,
        "source": "telegram",
        "user_id": update.effective_user.id,
        "chat_id": update.effective_chat.id
    })
    
    await update.message.reply_text(f"🔄 *Executing:* `{command}`\nTask ID: `{task_id}`", parse_mode='Markdown')
    
    # Process command
    result = await process_command(command, task_id)
    
    if result["status"] == "completed":
        await update.message.reply_text(f"✅ *Done!*\n{result.get('result', 'Task completed successfully')}", parse_mode='Markdown')
    else:
        await update.message.reply_text(f"❌ *Failed:*\n{result.get('error', 'Unknown error')}", parse_mode='Markdown')

async def telegram_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Schedule a task"""
    if len(context.args) < 2:
        await update.message.reply_text("❌ Usage: /schedule <task> <time>\nExample: /schedule 'backup files' 'daily 9am'")
        return
    
    time_spec = context.args[-1]
    task = ' '.join(context.args[:-1])
    
    # Store in Redis for scheduler
    if state.redis_client:
        await state.redis_client.setex(
            f"schedule:{task}", 
            86400 * 30,  # 30 days
            json.dumps({"task": task, "time": time_spec, "user_id": update.effective_user.id})
        )
    
    await update.message.reply_text(f"📅 *Scheduled:* `{task}` at `{time_spec}`", parse_mode='Markdown')

async def telegram_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show help"""
    help_text = """
🤖 *JARVIS Commands*

*PC Control:*
/cmd open <app> - Open application
/cmd browse <url> - Open browser
/cmd search <query> - Web search
/cmd screenshot - Take screenshot
/cmd download <url> - Download file

*System:*
/status - Agent status
/reports - Get reports
/schedule - Schedule tasks
/cancel <task_id> - Cancel task

*Voice:*
Send voice message to command JARVIS

Type any message to chat with me!
    """
    await update.message.reply_text(help_text, parse_mode='Markdown')

async def telegram_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle voice commands"""
    voice_file = await update.message.voice.get_file()
    voice_path = f"/tmp/voice_{update.update_id}.ogg"
    await voice_file.download_to_drive(voice_path)
    
    # Convert and transcribe
    try:
        import subprocess
        wav_path = voice_path.replace('.ogg', '.wav')
        subprocess.run(['ffmpeg', '-i', voice_path, wav_path], check=True)
        
        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio = recognizer.record(source)
        
        command = recognizer.recognize_google(audio)
        await update.message.reply_text(f"🎙️ *Heard:* `{command}`", parse_mode='Markdown')
        
        # Execute command
        task_id = f"voice_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        result = await process_command(command, task_id)
        
        if result["status"] == "completed":
            await update.message.reply_text(f"✅ {result.get('result', 'Done')}", parse_mode='Markdown')
        else:
            await update.message.reply_text(f"❌ {result.get('error', 'Failed')}", parse_mode='Markdown')
            
    except Exception as e:
        await update.message.reply_text(f"❌ Could not process voice: {str(e)}")
    finally:
        # Cleanup
        for path in [voice_path, voice_path.replace('.ogg', '.wav')]:
            if os.path.exists(path):
                os.remove(path)

async def telegram_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle regular text messages as commands"""
    text = update.message.text
    
    # Simple natural language processing
    if any(word in text.lower() for word in ['hello', 'hi', 'hey']):
        await update.message.reply_text(f"👋 Hello {update.effective_user.first_name}! How can I help?")
        return
    
    # Treat as command
    task_id = f"chat_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    result = await process_command(text, task_id)
    
    if result["status"] == "completed":
        await update.message.reply_text(result.get('result', 'Done'))
    else:
        # Fallback to chat response
        await update.message.reply_text(f"I'm not sure how to: *{text}*\nTry /help for commands.", parse_mode='Markdown')

# ============== VOICE INTERFACE ==============

class VoiceInterface:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts_engine = pyttsx3.init()
        self.listening = False
        
    def speak(self, text: str):
        """Text to speech"""
        self.tts_engine.say(text)
        self.tts_engine.runAndWait()
        
    def listen_continuous(self):
        """Continuous listening for wake word"""
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
            
        while self.listening:
            try:
                with self.microphone as source:
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=5)
                
                text = self.recognizer.recognize_google(audio).lower()
                
                # Wake word detection
                if "jarvis" in text:
                    # Extract command after wake word
                    command = text.split("jarvis")[-1].strip()
                    if command:
                        state.voice_queue.put(command)
                        
            except sr.WaitTimeoutError:
                pass
            except sr.UnknownValueError:
                pass
            except Exception as e:
                logger.error(f"Voice error: {e}")

# ============== COMMAND PROCESSING ==============

async def process_command(command: str, task_id: str) -> Dict:
    """Process a command and dispatch to appropriate agent"""
    
    # Parse command type
    cmd_lower = command.lower()
    
    # Determine target agent based on command
    if any(word in cmd_lower for word in ['open', 'close', 'click', 'type', 'screenshot', 'browse']):
        agent_type = "pc"
    elif any(word in cmd_lower for word in ['download', 'upload', 'file', 'folder']):
        agent_type = "pc"
    else:
        agent_type = "any"
    
    # Find available agent
    target_agent = None
    for agent_id, ws in state.connected_agents.items():
        if agent_type == "any" or agent_type in agent_id:
            target_agent = ws
            break
    
    if not target_agent:
        return {
            "task_id": task_id,
            "status": "failed",
            "error": "No PC agent connected. Please start your PC agent.",
            "timestamp": datetime.now().isoformat()
        }
    
    # Send command to agent
    try:
        await target_agent.send_json({
            "type": "command",
            "task_id": task_id,
            "command": command,
            "timestamp": datetime.now().isoformat()
        })
        
        # Wait for response (with timeout)
        # In production, use Redis/pub-sub for async responses
        return {
            "task_id": task_id,
            "status": "completed",
            "result": f"Command dispatched to agent: {command}",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "task_id": task_id,
            "status": "failed",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

# ============== FASTAPI APP ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("🚀 JARVIS Brain starting up...")
    
    # Connect Redis
    try:
        state.redis_client = redis.from_url(REDIS_URL)
        await state.redis_client.ping()
        logger.info("✅ Redis connected")
    except Exception as e:
        logger.warning(f"⚠️ Redis not available: {e}")
    
    # Start Telegram bot
    if TELEGRAM_TOKEN != "YOUR_TELEGRAM_BOT_TOKEN":
        state.telegram_app = Application.builder().token(TELEGRAM_TOKEN).build()
        
        # Add handlers
        state.telegram_app.add_handler(CommandHandler("start", telegram_start))
        state.telegram_app.add_handler(CommandHandler("status", telegram_status))
        state.telegram_app.add_handler(CommandHandler("cmd", telegram_cmd))
        state.telegram_app.add_handler(CommandHandler("schedule", telegram_schedule))
        state.telegram_app.add_handler(CommandHandler("help", telegram_help))
        state.telegram_app.add_handler(MessageHandler(filters.VOICE, telegram_voice))
        state.telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, telegram_text))
        
        await state.telegram_app.initialize()
        await state.telegram_app.start()
        logger.info("✅ Telegram bot started")
    else:
        logger.warning("⚠️ Telegram token not set, bot disabled")
    
    # Start voice interface in background thread
    if state.voice_enabled:
        voice = VoiceInterface()
        voice.listening = True
        voice_thread = threading.Thread(target=voice.listen_continuous)
        voice_thread.daemon = True
        voice_thread.start()
        logger.info("✅ Voice interface started")
    
    yield
    
    # Shutdown
    logger.info("🛑 JARVIS Brain shutting down...")
    if state.telegram_app:
        await state.telegram_app.stop()
    if state.redis_client:
        await state.redis_client.close()

app = FastAPI(
    title="JARVIS Brain",
    description="Central command server for JARVIS automation system",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============== API ENDPOINTS ==============

@app.get("/")
async def root():
    return {
        "name": "JARVIS Brain",
        "version": "1.0.0",
        "status": "online",
        "agents_connected": len(state.connected_agents),
        "capabilities": ["telegram", "voice", "websocket", "scheduler"]
    }

@app.get("/health")
async def health():
    return {"status": "healthy", "agents": len(state.connected_agents)}

@app.post("/command")
async def api_command(request: CommandRequest, background_tasks: BackgroundTasks):
    """Execute a command via API"""
    task_id = f"api_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    result = await process_command(request.command, task_id)
    return result

@app.get("/agents")
async def list_agents():
    """List connected agents"""
    return {
        "agents": [
            {"agent_id": aid, "status": "online"}
            for aid in state.connected_agents.keys()
        ]
    }

@app.get("/tasks")
async def list_tasks(limit: int = 50):
    """List recent tasks"""
    return {"tasks": state.task_history[-limit:]}

# ============== WEBSOCKET ENDPOINTS ==============

@app.websocket("/ws/agent/{agent_id}")
async def agent_websocket(websocket: WebSocket, agent_id: str):
    """WebSocket for PC agents to connect"""
    await websocket.accept()
    state.connected_agents[agent_id] = websocket
    logger.info(f"🔌 Agent connected: {agent_id}")
    
    try:
        while True:
            # Receive messages from agent
            data = await websocket.receive_json()
            
            if data.get("type") == "result":
                # Handle task result
                task_id = data.get("task_id")
                result = data.get("result")
                logger.info(f"✅ Task {task_id} completed: {result}")
                
                # Store in history
                state.task_history.append({
                    "task_id": task_id,
                    "result": result,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Notify via Telegram if from Telegram
                if task_id.startswith("tg_") and state.telegram_app:
                    chat_id = data.get("chat_id")
                    if chat_id:
                        await state.telegram_app.bot.send_message(
                            chat_id=chat_id,
                            text=f"✅ Task complete: {result}"
                        )
                        
            elif data.get("type") == "heartbeat":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        logger.info(f"🔌 Agent disconnected: {agent_id}")
    finally:
        if agent_id in state.connected_agents:
            del state.connected_agents[agent_id]

@app.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """WebSocket for web dashboard"""
    await websocket.accept()
    logger.info("📊 Dashboard connected")
    
    try:
        while True:
            # Send status updates
            await websocket.send_json({
                "type": "status",
                "agents": list(state.connected_agents.keys()),
                "queue_size": state.command_queue.qsize(),
                "timestamp": datetime.now().isoformat()
            })
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        logger.info("📊 Dashboard disconnected")

# ============== MAIN ==============

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=AWS_HOST,
        port=AWS_PORT,
        reload=True,
        log_level="info"
    )
