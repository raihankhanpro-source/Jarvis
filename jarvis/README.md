# 🤖 JARVIS - Just A Rather Very Intelligent System

A real "Ironman-style" distributed automation system with AWS as the brain, your Windows PC as the hands, and multi-modal interfaces (Telegram, Voice, Web Dashboard).

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         AWS (Brain) 🧠                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  FastAPI    │  │  Telegram   │  │  WebSocket Server       │  │
│  │  Server     │  │  Bot        │  │  (Agent/Dashboard)      │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  Redis      │  │  Scheduler  │  │  Voice Interface        │  │
│  │  Cache      │  │  (APScheduler)│  │  (STT/TTS)             │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                    Tailscale VPN (Secure)
                              │
┌─────────────────────────────────────────────────────────────────┐
│                      Windows PC (Hands) 🖥️                      │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  Desktop    │  │  Browser    │  │  File Manager           │  │
│  │  Control    │  │  Automation │  │  (Download/Upload)      │  │
│  │  (pyautogui)│  │  (Selenium) │  │                         │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  App        │  │  WebSocket  │  │  System Monitor         │  │
│  │  Controller │  │  Client     │  │  (psutil)               │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
┌─────────────────────────────────────────────────────────────────┐
│                      Interfaces 🎛️🎙️                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │  Telegram   │  │  Voice      │  │  Web Dashboard          │  │
│  │  (Mobile)   │  │  (Wake word)│  │  (React/Vite)           │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## ✨ Features

### 🤖 Core Capabilities
- **PC Control**: Open/close apps, click, type, screenshots
- **Browser Automation**: Navigate, search, click, download
- **File Management**: Download files, list directories
- **Scheduled Tasks**: Daily/weekly automation
- **System Monitoring**: CPU, memory, disk usage

### 📱 Interfaces
- **Telegram Bot**: Mobile control from anywhere
- **Voice Control**: "Hey JARVIS, open Chrome"
- **Web Dashboard**: Real-time monitoring and control

### 🔒 Security
- **Tailscale VPN**: Private network, no open ports
- **WebSocket**: Secure bidirectional communication
- **Environment Variables**: No hardcoded secrets

## 🚀 Quick Start

### Prerequisites
- AWS account (free tier works)
- Windows PC
- Telegram account
- Tailscale account (free)

### 1. Setup AWS Brain

```bash
# SSH into your AWS EC2 instance
ssh -i your-key.pem ubuntu@your-aws-ip

# Clone and deploy
git clone https://github.com/yourusername/jarvis.git
cd jarvis/deploy
chmod +x aws-deploy.sh
./aws-deploy.sh
```

Or manually:

```bash
# Install Docker & Docker Compose
sudo apt-get update
sudo apt-get install -y docker.io docker-compose

# Setup environment
cd tailscale
cp .env.example .env
# Edit .env with your credentials

# Start services
sudo docker-compose up -d
```

### 2. Get Telegram Bot Token

1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Create new bot: `/newbot`
3. Copy the token to your `.env` file

### 3. Setup Tailscale

1. Sign up at [tailscale.com](https://tailscale.com)
2. Create auth key: [Admin Console > Keys](https://login.tailscale.com/admin/settings/keys)
3. Add to `.env`: `TS_AUTHKEY=tskey-auth-...`

### 4. Install PC Agent on Windows

```powershell
# Run as Administrator
.\deploy\pc-agent-install.ps1
```

Or manually:

```powershell
# Create directories
mkdir $env:USERPROFILE\JARVIS\pc-agent
cd $env:USERPROFILE\JARVIS\pc-agent

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
$env:JARVIS_AGENT_ID="pc-main"
$env:JARVIS_BRAIN_URL="ws://YOUR_TAILSCALE_IP:8000/ws/agent/"

# Run agent
python main.py
```

### 5. Access Web Dashboard

Open your browser to: `http://YOUR_TAILSCALE_IP`

## 📱 Usage

### Telegram Commands

```
/start - Welcome message
/status - Check agent status
/cmd <command> - Execute PC command
/schedule <task> <time> - Schedule task
/reports - Get daily reports
/help - Show all commands
```

### Voice Commands (Wake word: "JARVIS")

```
"JARVIS, open Chrome"
"JARVIS, take a screenshot"
"JARVIS, search for weather"
"JARVIS, system info"
```

### Available PC Commands

| Command | Description |
|---------|-------------|
| `open chrome` | Open Chrome browser |
| `open notepad` | Open Notepad |
| `open calculator` | Open Calculator |
| `close chrome` | Close Chrome |
| `screenshot` | Take desktop screenshot |
| `browse google.com` | Navigate to website |
| `search <query>` | Search on Google |
| `download <url>` | Download file |
| `list files` | List downloads folder |
| `system info` | Show system stats |
| `click 100 200` | Click at coordinates |
| `type <text>` | Type text |
| `press enter` | Press key |

### Web Dashboard Features

- 📊 Real-time system stats
- 🖥️ Agent monitoring
- 📜 Task history
- 🎮 Quick action buttons
- 📝 Command terminal
- ⚙️ Settings panel

## 🔧 Configuration

### Environment Variables

#### AWS Brain
```env
JARVIS_TELEGRAM_TOKEN=your_bot_token
JARVIS_REDIS_URL=redis://localhost:6379
JARVIS_HOST=0.0.0.0
JARVIS_PORT=8000
```

#### PC Agent
```env
JARVIS_AGENT_ID=pc-main
JARVIS_BRAIN_URL=ws://tailscale-ip:8000/ws/agent/
JARVIS_SCREENSHOT_DIR=C:\Users\You\JARVIS\screenshots
JARVIS_DOWNLOAD_DIR=C:\Users\You\JARVIS\downloads
JARVIS_TAILSCALE=false
```

### Tailscale Setup

```bash
# On AWS
sudo tailscale up --authkey $TS_AUTHKEY

# On Windows PC
tailscale up --authkey $TS_AUTHKEY

# Get Tailscale IP
tailscale ip -4
```

## 📁 Project Structure

```
jarvis/
├── aws-brain/           # AWS Brain server
│   ├── main.py         # FastAPI + Telegram + Voice
│   ├── requirements.txt
│   └── Dockerfile
├── pc-agent/           # Windows PC agent
│   ├── main.py        # Desktop/Browser automation
│   ├── requirements.txt
│   └── agent.service  # Windows service config
├── web-dashboard/      # React web interface
│   ├── src/
│   ├── dist/          # Built files
│   └── package.json
├── tailscale/         # VPN configuration
│   ├── docker-compose.yml
│   └── .env.example
├── deploy/            # Deployment scripts
│   ├── aws-deploy.sh
│   └── pc-agent-install.ps1
└── README.md
```

## 🛠️ Development

### Run Brain Locally

```bash
cd aws-brain
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Run PC Agent Locally

```bash
cd pc-agent
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Build Web Dashboard

```bash
cd web-dashboard
npm install
npm run build
```

## 🔐 Security Notes

- ✅ All communication via Tailscale VPN
- ✅ No ports exposed to public internet
- ✅ Environment variables for secrets
- ✅ WebSocket with reconnection
- ⚠️ Keep your `.env` file secure
- ⚠️ Don't commit credentials to git

## 🐛 Troubleshooting

### Agent won't connect
1. Check Tailscale is running on both sides
2. Verify `JARVIS_BRAIN_URL` uses Tailscale IP
3. Check firewall rules

### Telegram bot not responding
1. Verify bot token in `.env`
2. Check bot is started: `/start`
3. Check AWS security group allows outbound

### Voice not working
1. Install PyAudio: `pip install pyaudio`
2. Check microphone permissions
3. Try different microphone

### Browser automation fails
1. Install Chrome
2. ChromeDriver will auto-install
3. Check Chrome is not running as admin

## 📜 License

MIT License - See LICENSE file

## 🙏 Credits

- FastAPI - Web framework
- python-telegram-bot - Telegram integration
- Selenium - Browser automation
- pyautogui - Desktop automation
- Tailscale - Secure networking

---

**Built with ❤️ for automation enthusiasts**
