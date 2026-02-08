"""
Shared configuration for JARVIS system
"""

import os
from dataclasses import dataclass
from typing import Optional

@dataclass
class BrainConfig:
    """AWS Brain configuration"""
    telegram_token: str = ""
    redis_url: str = "redis://localhost:6379"
    host: str = "0.0.0.0"
    port: int = 8000
    voice_enabled: bool = True
    
    @classmethod
    def from_env(cls) -> 'BrainConfig':
        return cls(
            telegram_token=os.getenv("JARVIS_TELEGRAM_TOKEN", ""),
            redis_url=os.getenv("JARVIS_REDIS_URL", "redis://localhost:6379"),
            host=os.getenv("JARVIS_HOST", "0.0.0.0"),
            port=int(os.getenv("JARVIS_PORT", "8000")),
            voice_enabled=os.getenv("JARVIS_VOICE_ENABLED", "true").lower() == "true"
        )

@dataclass
class AgentConfig:
    """PC Agent configuration"""
    agent_id: str = "pc-main"
    brain_url: str = "ws://localhost:8000"
    screenshot_dir: str = ""
    download_dir: str = ""
    tailscale_enabled: bool = False
    
    @classmethod
    def from_env(cls) -> 'AgentConfig':
        home = os.path.expanduser("~")
        return cls(
            agent_id=os.getenv("JARVIS_AGENT_ID", f"pc-{os.getlogin()}"),
            brain_url=os.getenv("JARVIS_BRAIN_URL", "ws://localhost:8000"),
            screenshot_dir=os.getenv("JARVIS_SCREENSHOT_DIR", os.path.join(home, "JARVIS", "screenshots")),
            download_dir=os.getenv("JARVIS_DOWNLOAD_DIR", os.path.join(home, "JARVIS", "downloads")),
            tailscale_enabled=os.getenv("JARVIS_TAILSCALE", "false").lower() == "true"
        )

@dataclass
class TailscaleConfig:
    """Tailscale VPN configuration"""
    auth_key: str = ""
    hostname: str = "jarvis"
    
    @classmethod
    def from_env(cls) -> 'TailscaleConfig':
        return cls(
            auth_key=os.getenv("TS_AUTHKEY", ""),
            hostname=os.getenv("TS_HOSTNAME", "jarvis")
        )

# Default commands
DEFAULT_COMMANDS = {
    "open": ["chrome", "firefox", "edge", "notepad", "calc", "explorer", "cmd", "powershell", "vscode"],
    "close": ["chrome", "firefox", "edge", "notepad"],
    "browse": ["google.com", "youtube.com", "github.com"],
    "search": ["google", "youtube", "github"],
}

# Command aliases
COMMAND_ALIASES = {
    "chrome": "google chrome",
    "browser": "chrome",
    "calc": "calculator",
    "notepad": "notepad.exe",
    "cmd": "command prompt",
    "vscode": "visual studio code",
}
