#!/usr/bin/env python3
"""
JARVIS PC Agent - Windows Automation Agent
Runs on your PC, connects to AWS Brain, executes desktop/browser tasks
"""

import asyncio
import json
import logging
import os
import re
import subprocess
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import threading
import queue

import websockets
import pyautogui
import psutil
from PIL import Image
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pyperclip
import keyboard
import mouse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Disable pyautogui failsafe for automation
pyautogui.FAILSAFE = False

# Configuration
AGENT_ID = os.getenv("JARVIS_AGENT_ID", f"pc-{uuid.getnode():012x}")
BRAIN_WS_URL = os.getenv("JARVIS_BRAIN_URL", "ws://localhost:8000/ws/agent/")
SCREENSHOT_DIR = os.getenv("JARVIS_SCREENSHOT_DIR", os.path.expanduser("~/JARVIS/screenshots"))
DOWNLOAD_DIR = os.getenv("JARVIS_DOWNLOAD_DIR", os.path.expanduser("~/JARVIS/downloads"))
TAILSCALE_ENABLED = os.getenv("JARVIS_TAILSCALE", "false").lower() == "true"

# Ensure directories exist
Path(SCREENSHOT_DIR).mkdir(parents=True, exist_ok=True)
Path(DOWNLOAD_DIR).mkdir(parents=True, exist_ok=True)

class BrowserController:
    """Handles browser automation with Selenium"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        
    def start(self):
        """Start Chrome browser"""
        if self.driver:
            return
            
        chrome_options = Options()
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument(f"--download-default-directory={DOWNLOAD_DIR}")
        chrome_options.add_experimental_option("prefs", {
            "download.default_directory": DOWNLOAD_DIR,
            "download.prompt_for_download": False,
        })
        
        # Use existing Chrome if available
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("🌐 Chrome browser started")
        except Exception as e:
            logger.error(f"Failed to start Chrome: {e}")
            raise
            
    def navigate(self, url: str):
        """Navigate to URL"""
        if not self.driver:
            self.start()
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        self.driver.get(url)
        logger.info(f"🌐 Navigated to {url}")
        
    def search(self, query: str, engine: str = "google"):
        """Search on specified engine"""
        if not self.driver:
            self.start()
            
        if engine == "google":
            self.driver.get(f"https://www.google.com/search?q={query.replace(' ', '+')}")
        elif engine == "youtube":
            self.driver.get(f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}")
        elif engine == "github":
            self.driver.get(f"https://github.com/search?q={query.replace(' ', '+')}")
            
        logger.info(f"🔍 Searched: {query}")
        
    def click(self, xpath: str = None, text: str = None):
        """Click element by xpath or text"""
        if not self.driver:
            raise Exception("Browser not started")
            
        if xpath:
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            element.click()
        elif text:
            element = WebDriverWait(self.driver, 10).until(
                EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(), '{text}')]"))
            )
            element.click()
            
    def type_text(self, text: str, xpath: str = None):
        """Type text into element"""
        if not self.driver:
            raise Exception("Browser not started")
            
        if xpath:
            element = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.XPATH, xpath))
            )
            element.clear()
            element.send_keys(text)
        else:
            # Type to active element
            active = self.driver.switch_to.active_element
            active.send_keys(text)
            
    def screenshot(self, filename: str = None) -> str:
        """Take browser screenshot"""
        if not self.driver:
            raise Exception("Browser not started")
            
        if not filename:
            filename = f"browser_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)
        self.driver.save_screenshot(filepath)
        logger.info(f"📸 Screenshot saved: {filepath}")
        return filepath
        
    def get_page_info(self) -> Dict:
        """Get current page info"""
        if not self.driver:
            return {}
        return {
            "url": self.driver.current_url,
            "title": self.driver.title
        }
        
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            self.driver = None
            logger.info("🌐 Browser closed")

class DesktopController:
    """Handles desktop automation with pyautogui"""
    
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        
    def screenshot(self, filename: str = None) -> str:
        """Take desktop screenshot"""
        if not filename:
            filename = f"desktop_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        filepath = os.path.join(SCREENSHOT_DIR, filename)
        pyautogui.screenshot(filepath)
        logger.info(f"📸 Desktop screenshot: {filepath}")
        return filepath
        
    def click(self, x: int, y: int):
        """Click at coordinates"""
        pyautogui.click(x, y)
        
    def right_click(self, x: int, y: int):
        """Right click at coordinates"""
        pyautogui.rightClick(x, y)
        
    def double_click(self, x: int, y: int):
        """Double click at coordinates"""
        pyautogui.doubleClick(x, y)
        
    def type_text(self, text: str, interval: float = 0.01):
        """Type text"""
        pyautogui.typewrite(text, interval=interval)
        
    def press_key(self, key: str):
        """Press single key"""
        pyautogui.press(key)
        
    def hotkey(self, *keys: str):
        """Press key combination"""
        pyautogui.hotkey(*keys)
        
    def move_mouse(self, x: int, y: int, duration: float = 0.5):
        """Move mouse to position"""
        pyautogui.moveTo(x, y, duration=duration)
        
    def scroll(self, amount: int, x: int = None, y: int = None):
        """Scroll at position"""
        if x and y:
            pyautogui.scroll(amount, x, y)
        else:
            pyautogui.scroll(amount)
            
    def find_and_click(self, image_path: str, confidence: float = 0.9):
        """Find image on screen and click it"""
        location = pyautogui.locateOnScreen(image_path, confidence=confidence)
        if location:
            center = pyautogui.center(location)
            pyautogui.click(center)
            return True
        return False

class AppController:
    """Handles application launching and management"""
    
    APP_PATHS = {
        "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "firefox": r"C:\Program Files\Mozilla Firefox\firefox.exe",
        "edge": r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "notepad": "notepad.exe",
        "calc": "calc.exe",
        "explorer": "explorer.exe",
        "cmd": "cmd.exe",
        "powershell": "powershell.exe",
        "vscode": r"C:\Users\%USERNAME%\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        "spotify": r"C:\Users\%USERNAME%\AppData\Roaming\Spotify\Spotify.exe",
        "discord": r"C:\Users\%USERNAME%\AppData\Local\Discord\app-1.0.9015\Discord.exe",
    }
    
    def open(self, app_name: str, args: List[str] = None):
        """Open application"""
        app_name = app_name.lower()
        
        # Try known paths
        if app_name in self.APP_PATHS:
            path = os.path.expandvars(self.APP_PATHS[app_name])
            if os.path.exists(path):
                cmd = [path] + (args or [])
                subprocess.Popen(cmd, shell=True)
                logger.info(f"🚀 Opened {app_name}")
                return True
                
        # Try to find in PATH
        try:
            subprocess.Popen([app_name] + (args or []), shell=True)
            logger.info(f"🚀 Opened {app_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to open {app_name}: {e}")
            return False
            
    def close(self, app_name: str):
        """Close application by name"""
        closed = False
        for proc in psutil.process_iter(['name', 'pid']):
            if app_name.lower() in proc.info['name'].lower():
                try:
                    psutil.Process(proc.info['pid']).terminate()
                    closed = True
                    logger.info(f"🛑 Closed {proc.info['name']}")
                except Exception as e:
                    logger.error(f"Failed to close {app_name}: {e}")
        return closed
        
    def list_windows(self) -> List[Dict]:
        """List open windows"""
        try:
            import pygetwindow as gw
            windows = gw.getAllWindows()
            return [{"title": w.title, "left": w.left, "top": w.top, 
                    "width": w.width, "height": w.height} for w in windows if w.title]
        except ImportError:
            return []
            
    def focus_window(self, title: str):
        """Focus window by title"""
        try:
            import pygetwindow as gw
            window = gw.getWindowsWithTitle(title)[0]
            window.activate()
            return True
        except Exception as e:
            logger.error(f"Failed to focus window: {e}")
            return False

class FileController:
    """Handles file operations"""
    
    def download_file(self, url: str, filename: str = None) -> str:
        """Download file from URL"""
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            if not filename:
                filename = url.split('/')[-1] or f"download_{int(time.time())}"
                
            filepath = os.path.join(DOWNLOAD_DIR, filename)
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
                    
            logger.info(f"⬇️ Downloaded: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Download failed: {e}")
            raise
            
    def list_directory(self, path: str = None) -> List[Dict]:
        """List directory contents"""
        path = path or DOWNLOAD_DIR
        items = []
        for item in os.listdir(path):
            item_path = os.path.join(path, item)
            items.append({
                "name": item,
                "type": "directory" if os.path.isdir(item_path) else "file",
                "size": os.path.getsize(item_path) if os.path.isfile(item_path) else None,
                "modified": datetime.fromtimestamp(os.path.getmtime(item_path)).isoformat()
            })
        return items
        
    def read_file(self, filepath: str) -> str:
        """Read file contents"""
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
            
    def write_file(self, filepath: str, content: str):
        """Write to file"""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
            
    def delete_file(self, filepath: str):
        """Delete file"""
        if os.path.exists(filepath):
            os.remove(filepath)
            return True
        return False

class CommandParser:
    """Parse natural language commands"""
    
    def __init__(self):
        self.browser = BrowserController()
        self.desktop = DesktopController()
        self.apps = AppController()
        self.files = FileController()
        
    async def execute(self, command: str) -> Dict[str, Any]:
        """Execute parsed command"""
        cmd_lower = command.lower()
        
        # Browser commands
        if any(x in cmd_lower for x in ['open chrome', 'open browser', 'start chrome']):
            self.browser.start()
            return {"action": "browser_start", "result": "Chrome started"}
            
        elif 'go to' in cmd_lower or 'navigate to' in cmd_lower:
            url = self._extract_url(command)
            self.browser.navigate(url)
            return {"action": "navigate", "url": url, "result": f"Navigated to {url}"}
            
        elif 'search' in cmd_lower:
            query = command.split('search')[-1].strip()
            self.browser.search(query)
            return {"action": "search", "query": query, "result": f"Searched: {query}"}
            
        elif 'browser screenshot' in cmd_lower or 'web screenshot' in cmd_lower:
            path = self.browser.screenshot()
            return {"action": "screenshot", "path": path}
            
        elif 'close browser' in cmd_lower:
            self.browser.close()
            return {"action": "browser_close", "result": "Browser closed"}
            
        # Desktop commands
        elif 'screenshot' in cmd_lower or 'capture screen' in cmd_lower:
            path = self.desktop.screenshot()
            return {"action": "screenshot", "path": path}
            
        elif 'click' in cmd_lower:
            # Parse coordinates: "click 100 200"
            coords = re.findall(r'\d+', command)
            if len(coords) >= 2:
                self.desktop.click(int(coords[0]), int(coords[1]))
                return {"action": "click", "coords": coords[:2]}
                
        elif 'type' in cmd_lower:
            text = command.split('type')[-1].strip()
            self.desktop.type_text(text)
            return {"action": "type", "text": text}
            
        elif 'press' in cmd_lower:
            key = command.split('press')[-1].strip()
            self.desktop.press_key(key)
            return {"action": "press", "key": key}
            
        # App commands
        elif 'open' in cmd_lower:
            app = command.split('open')[-1].strip()
            success = self.apps.open(app)
            return {"action": "open_app", "app": app, "success": success}
            
        elif 'close' in cmd_lower:
            app = command.split('close')[-1].strip()
            success = self.apps.close(app)
            return {"action": "close_app", "app": app, "success": success}
            
        # File commands
        elif 'download' in cmd_lower:
            url = self._extract_url(command)
            path = self.files.download_file(url)
            return {"action": "download", "path": path}
            
        elif 'list files' in cmd_lower or 'show downloads' in cmd_lower:
            files = self.files.list_directory()
            return {"action": "list_files", "files": files}
            
        # System info
        elif 'system info' in cmd_lower or 'status' in cmd_lower:
            return self._get_system_info()
            
        else:
            return {"action": "unknown", "error": f"Unknown command: {command}"}
            
    def _extract_url(self, text: str) -> str:
        """Extract URL from text"""
        url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
        match = re.search(url_pattern, text)
        if match:
            return match.group()
        # Try to find domain-like strings
        words = text.split()
        for word in words:
            if '.' in word and not word.startswith(('open', 'go', 'to')):
                return word.strip('.,;')
        return "google.com"
        
    def _get_system_info(self) -> Dict:
        """Get system information"""
        return {
            "cpu_percent": psutil.cpu_percent(),
            "memory": psutil.virtual_memory()._asdict(),
            "disk": psutil.disk_usage('/')._asdict(),
            "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat(),
            "screen": {"width": self.desktop.screen_width, "height": self.desktop.screen_height}
        }

class PCAgent:
    """Main PC Agent class"""
    
    def __init__(self):
        self.ws = None
        self.connected = False
        self.reconnect_delay = 5
        self.command_parser = CommandParser()
        self.running = True
        
    async def connect(self):
        """Connect to AWS Brain"""
        ws_url = f"{BRAIN_WS_URL}{AGENT_ID}"
        
        while self.running:
            try:
                logger.info(f"🔌 Connecting to {ws_url}...")
                async with websockets.connect(ws_url) as websocket:
                    self.ws = websocket
                    self.connected = True
                    logger.info("✅ Connected to JARVIS Brain")
                    
                    # Start heartbeat
                    heartbeat_task = asyncio.create_task(self._heartbeat())
                    
                    # Listen for commands
                    await self._listen()
                    
                    heartbeat_task.cancel()
                    
            except Exception as e:
                logger.error(f"Connection error: {e}")
                self.connected = False
                
            if self.running:
                logger.info(f"🔄 Reconnecting in {self.reconnect_delay}s...")
                await asyncio.sleep(self.reconnect_delay)
                
    async def _listen(self):
        """Listen for commands from brain"""
        try:
            async for message in self.ws:
                data = json.loads(message)
                
                if data.get("type") == "command":
                    task_id = data.get("task_id")
                    command = data.get("command")
                    
                    logger.info(f"📥 Received command: {command}")
                    
                    # Execute command
                    try:
                        result = await self.command_parser.execute(command)
                        response = {
                            "type": "result",
                            "task_id": task_id,
                            "status": "completed",
                            "result": result,
                            "timestamp": datetime.now().isoformat()
                        }
                    except Exception as e:
                        response = {
                            "type": "result",
                            "task_id": task_id,
                            "status": "failed",
                            "error": str(e),
                            "timestamp": datetime.now().isoformat()
                        }
                        
                    await self.ws.send(json.dumps(response))
                    logger.info(f"📤 Sent result for task {task_id}")
                    
        except websockets.exceptions.ConnectionClosed:
            logger.warning("Connection closed")
            self.connected = False
            
    async def _heartbeat(self):
        """Send periodic heartbeats"""
        while self.connected:
            try:
                await self.ws.send(json.dumps({"type": "heartbeat"}))
                await asyncio.sleep(30)
            except:
                break
                
    def stop(self):
        """Stop the agent"""
        self.running = False
        self.command_parser.browser.close()
        logger.info("🛑 Agent stopped")

async def main():
    """Main entry point"""
    agent = PCAgent()
    
    # Handle graceful shutdown
    try:
        await agent.connect()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())
