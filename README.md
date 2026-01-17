# Shrooms

**Autonomous AI-Powered Mushroom Cultivation System**

A real-time cultivation monitoring system that combines a Python livestream generator with a Next.js dashboard, powered by Google Gemini AI for autonomous environmental control.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         System Architecture                          │
└─────────────────────────────────────────────────────────────────────┘

RTMP INGEST SERVICE (Python)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ingest.py (RTMPIngest)
    ├─ Captures frames from Logitech C920 webcam
    └─ FFmpeg encodes → pushes to RTMP ingest
       └─ CDN repackages as HLS (.m3u8)

                              ↓ RTMP Ingest

LANDING PAGE (Next.js Dashboard)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ├─ LiveStream component (HLS.js player)
  ├─ SensorDashboard (real-time gauges + 24h charts)
  ├─ Terminal (AI activity log)
  └─ About (hardware/software specs)

API ROUTE: /api/gemini
━━━━━━━━━━━━━━━━━━━━━
  GET  → Returns sensor readings + historical logs
  POST → Triggers AI analysis (throttled to 2min)
         └─ Gemini analyzes conditions
         └─ Returns control actions
```

---

## Tech Stack

### Frontend (Dashboard)
| Technology | Version | Purpose |
|------------|---------|---------|
| Next.js | 14.0 | React framework |
| React | 18.2 | UI library |
| Tailwind CSS | 3.4 | Styling |
| TypeScript | 5.0 | Type safety |
| HLS.js | 1.4 | Video playback |

### Backend (Livestream)
| Technology | Version | Purpose |
|------------|---------|---------|
| Python | 3.11 | Runtime |
| Pillow | 10.0 | Image processing |
| NumPy | 1.24 | Array operations |
| FFmpeg | latest | Video encoding |
| Docker | - | Containerization |

### External Services
| Service | Purpose |
|---------|---------|
| Google Gemini 3 Flash | AI analysis engine |
| Cloudflare Stream | RTMP ingest + HLS delivery |
| Railway | Deployment platform |

---

## Hardware Setup

### Raspberry Pi 4B Wiring Diagram

```
                    ┌─────────────────────────────────────┐
                    │         RASPBERRY PI 4B             │
                    │                                     │
   3.3V (Pin 1) ────┤►  VCC                              │
   GND  (Pin 6) ────┤►  GND                              │
                    │                                     │
                    │  ┌─────────────────────────────┐   │
                    │  │        GPIO HEADER          │   │
                    │  │                             │   │
                    │  │  GPIO 4  (Pin 7)  ◄─────────┼───┼──── DHT22 DATA
                    │  │  GPIO 14 (Pin 8)  ◄─────────┼───┼──── MH-Z19B TX
                    │  │  GPIO 15 (Pin 10) ─────────►┼───┼──── MH-Z19B RX
                    │  │  GPIO 17 (Pin 11) ─────────►┼───┼──── RELAY CH1 (Humidifier)
                    │  │  GPIO 27 (Pin 13) ─────────►┼───┼──── RELAY CH2 (Fan)
                    │  │  GPIO 22 (Pin 15) ─────────►┼───┼──── RELAY CH3 (Heater)
                    │  │                             │   │
                    │  └─────────────────────────────┘   │
                    │                                     │
                    │  USB 3.0 ◄─────────────────────────┼──── Logitech C920 Webcam
                    │  USB-C   ◄───── 5V 3A Power Supply │
                    │  Ethernet ◄──── Cat6 to Router     │
                    │                                     │
                    └─────────────────────────────────────┘
```

### Sensor Wiring Details

#### DHT22 Temperature & Humidity Sensor
```
DHT22 Pin    →    Raspberry Pi
─────────────────────────────
VCC (Pin 1)  →    3.3V (Pin 1)
DATA (Pin 2) →    GPIO 4 (Pin 7) + 10kΩ pull-up to 3.3V
NC (Pin 3)   →    Not connected
GND (Pin 4)  →    GND (Pin 6)
```

#### MH-Z19B CO2 Sensor (UART)
```
MH-Z19B Pin  →    Raspberry Pi
─────────────────────────────
VIN          →    5V (Pin 2)
GND          →    GND (Pin 14)
TX           →    GPIO 15 / RXD (Pin 10)
RX           →    GPIO 14 / TXD (Pin 8)
```

#### 4-Channel Relay Module (5V)
```
Relay Pin    →    Raspberry Pi
─────────────────────────────
VCC          →    5V (Pin 4)
GND          →    GND (Pin 9)
IN1          →    GPIO 17 (Pin 11) - Humidifier
IN2          →    GPIO 27 (Pin 13) - FAE Fan
IN3          →    GPIO 22 (Pin 15) - Heater
IN4          →    GPIO 23 (Pin 16) - Light (optional)
```

### Grow Chamber Layout

```
┌──────────────────────────────────────────────────────────────┐
│                      GROW CHAMBER                             │
│  ┌────────────────────────────────────────────────────────┐  │
│  │                                                        │  │
│  │    ┌─────────┐                        ┌─────────┐     │  │
│  │    │ DHT22   │                        │ MH-Z19B │     │  │
│  │    │ ○ ○ ○ ○ │  Sensor Cluster        │ ▣▣▣▣▣▣▣ │     │  │
│  │    └────┬────┘  (mounted at canopy    └────┬────┘     │  │
│  │         │        height ~15cm)             │          │  │
│  │         └──────────────┬───────────────────┘          │  │
│  │                        │                              │  │
│  │    ╔═══════════════════╧════════════════════════╗     │  │
│  │    ║          SUBSTRATE TRAY                    ║     │  │
│  │    ║    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░     ║     │  │
│  │    ║    ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░     ║     │  │
│  │    ╚════════════════════════════════════════════╝     │  │
│  │                                                        │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                              │
│  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────────────┐   │
│  │ FAN  │  │HUMID │  │HEATER│  │LIGHT │  │   WEBCAM     │   │
│  │ ◎    │  │ ≋≋≋  │  │ ∿∿∿  │  │ ☼    │  │   ◉──────   │   │
│  └──┬───┘  └──┬───┘  └──┬───┘  └──┬───┘  └──────────────┘   │
│     │         │         │         │              │           │
│  ───┴─────────┴─────────┴─────────┴──────────────┴───────── │
│                    RELAY MODULE + USB                        │
│                           │                                  │
│                    ┌──────┴──────┐                          │
│                    │ Raspberry Pi │                          │
│                    └─────────────┘                          │
└──────────────────────────────────────────────────────────────┘
```

---

## Sensor System

### Monitored Parameters

| Parameter | Optimal Range | Sensor | Accuracy | Sample Rate |
|-----------|---------------|--------|----------|-------------|
| Temperature | 20-24°C | DHT22 | ±0.5°C | Every 2s |
| Humidity | 85-95% RH | DHT22 | ±2-5% | Every 2s |
| CO2 | 600-1200 ppm | MH-Z19B | ±50ppm | Every 5s |
| Light | 12h on/12h off | GPIO relay | N/A | Scheduled |

### Timing & Intervals

```
┌─────────────────────────────────────────────────────────────┐
│                    SYSTEM TIMING DIAGRAM                     │
└─────────────────────────────────────────────────────────────┘

SENSOR POLLING
━━━━━━━━━━━━━━
  DHT22 read ────────► Every 2 seconds (hardware limitation)
  MH-Z19B read ──────► Every 5 seconds (UART command/response)
  Light state ───────► Checked on each API call

DASHBOARD REFRESH
━━━━━━━━━━━━━━━━━
  GET /api/gemini ───► Every 30 seconds
    └─► Returns current sensor snapshot
    └─► Returns last 100 log entries
    └─► Returns throttle status

GEMINI AI ANALYSIS
━━━━━━━━━━━━━━━━━━
  POST /api/gemini ──► Every 2 minutes (120,000ms throttle)
    └─► Builds context: current reading + last 10 historical
    └─► Sends to Gemini 3 Flash API
    └─► Receives JSON response: thought, action, status, detail
    └─► Executes control action if needed
    └─► Logs entry to storage

CONTROL ACTIONS
━━━━━━━━━━━━━━━
  HUMIDIFIER_PULSE_3S ──► 3 second relay activation
  HUMIDIFIER_PULSE_10S ─► 10 second relay activation
  FAN_CYCLE_30S ────────► 30 second FAE cycle
  FAN_CYCLE_60S ────────► 60 second FAE cycle
  HEATER_BOOST_5MIN ────► 5 minute heating cycle

LIVESTREAM
━━━━━━━━━━
  Webcam capture ────► 24 FPS continuous
  RTMP push ─────────► Continuous to CDN ingest
```

### Reading Flow

```
Raspberry Pi                    Railway Server                 Client Browser
     │                                │                              │
     │  [Every 2s]                    │                              │
     ├─► DHT22.read()                 │                              │
     ├─► MH-Z19B.read()               │                              │
     │                                │                              │
     │                                │    [Every 30s]               │
     │                                │◄─────────────────────────────┤ GET /api/gemini
     │                                │                              │
     │                                ├─► getCurrentSensorData()     │
     │                                │     ├─ Apply lerp smoothing  │
     │                                │     └─ Clamp to bounds       │
     │                                │                              │
     │                                ├─────────────────────────────►│ Return sensors + logs
     │                                │                              │
     │                                │    [Every 2min]              │
     │                                │◄─────────────────────────────┤ POST /api/gemini
     │                                │                              │
     │                                ├─► buildContext()             │
     │                                │     └─ Last 10 readings      │
     │                                │                              │
     │                                ├─► callGeminiAPI()            │
     │                                │     └─ Gemini API            │
     │                                │                              │
     │                                ├─► executeAction()            │
     │◄───────────────────────────────┤     └─ GPIO command          │
     │  RELAY_TRIGGER                 │                              │
     │                                ├─────────────────────────────►│ Return AI response
     │                                │                              │
```

### Control Actions

```python
CONTROL_ACTIONS = [
    "HUMIDIFIER_PULSE_3S",   # Quick humidity boost
    "HUMIDIFIER_PULSE_10S",  # Extended humidity boost
    "FAN_CYCLE_30S",         # Brief FAE cycle
    "FAN_CYCLE_60S",         # Extended FAE cycle
    "HEATER_BOOST_5MIN",     # Temperature correction
    "NONE"                   # No action needed
]
```

---

## Video Pipeline

Live webcam feed from the grow chamber:

```python
# Frame capture from webcam
def capture_frame(camera):
    ret, frame = camera.read()
    return frame
```

### Frame Pipeline

1. Capture frame from USB webcam (Logitech C920)
2. Encode with FFmpeg (libx264, 2500k bitrate)
3. Push to RTMP ingest endpoint
4. CDN repackages as HLS for browser playback

---

## Project Structure

```
shrooms/
├── landing/                     # Next.js dashboard
│   ├── app/
│   │   ├── page.tsx            # Main layout
│   │   ├── api/gemini/route.ts # AI + sensor API
│   │   └── globals.css         # Design tokens
│   ├── components/
│   │   ├── LiveStream.tsx      # HLS player
│   │   ├── SensorDashboard.tsx # Gauges + charts
│   │   ├── Terminal.tsx        # AI activity log
│   │   └── About.tsx           # Specs display
│   └── lib/
│       └── storage.ts          # JSON persistence
│
├── livestream/                  # Python RTMP ingest
│   ├── ingest.py               # Main engine
│   ├── config.py               # Constants
│   └── Dockerfile
│
└── examples/                    # Code examples
    ├── sensors.py              # Sensor reading
    ├── ingest.py               # RTMP ingest logic
    └── ai_integration.ts       # Gemini API
```

---

## AI System Prompt

The Gemini AI operates with this context:

```
You are an autonomous cultivation AI monitoring a grow chamber.

Current conditions: {temp}°C, {humidity}%, {co2}ppm
Historical trend: [last 10 readings]

Analyze conditions and respond with:
{
  "thought": "Analysis of current state",
  "action": "CONTROL_ACTION | NONE",
  "status": "OPTIMAL | ADJUSTING | MONITORING",
  "detail": "Technical metrics"
}

Optimal ranges:
- Temperature: 20-24°C (fruiting), 24-28°C (colonization)
- Humidity: 85-95% (high for pinning)
- CO2: <1200ppm (fresh air promotes fruiting)
```

---

## Deployment

### Railway.app Setup

```yaml
# railway.toml
[build]
  builder = "dockerfile"

[deploy]
  healthcheck = "/api/health"
  restartPolicyType = "ON_FAILURE"
```

### Environment Variables

```bash
# Required (values not shown)
GEMINI_API_KEY=
RTMP_URL=
STREAM_KEY=
NEXT_PUBLIC_STREAM_EMBED_URL=
```

---

## License

MIT
