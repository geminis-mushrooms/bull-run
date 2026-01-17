/**
 * AI Integration Module
 * =====================
 *
 * Google Gemini AI integration for autonomous environmental
 * monitoring and control decisions.
 *
 * The AI analyzes sensor data and returns control recommendations
 * in a structured JSON format.
 */

// Types
interface SensorReading {
  temperature: number;
  humidity: number;
  co2: number;
  lightOn: boolean;
  timestamp: string;
}

interface AIResponse {
  thought: string;
  action: ControlAction;
  status: "OPTIMAL" | "ADJUSTING" | "MONITORING" | "ALERT";
  detail: string;
}

type ControlAction =
  | "HUMIDIFIER_PULSE_3S"
  | "HUMIDIFIER_PULSE_10S"
  | "FAN_CYCLE_30S"
  | "FAN_CYCLE_60S"
  | "HEATER_BOOST_5MIN"
  | "NONE";

interface LogEntry extends AIResponse {
  timestamp: string;
  sensors: SensorReading;
}

// Configuration
const THROTTLE_INTERVAL = 120_000; // 2 minutes
const MAX_LOG_ENTRIES = 100;

// System prompt for Gemini
const SYSTEM_PROMPT = `You are Gemini, an autonomous AI monitoring a Bull Run (Psilocybe cubensis) cultivation chamber.

Your role is to analyze environmental conditions and recommend control actions to maintain optimal growing conditions.

OPTIMAL RANGES:
- Temperature: 20-24°C (fruiting phase), 24-28°C (colonization)
- Humidity: 85-95% (high humidity promotes pinning)
- CO2: <1200 ppm (fresh air exchange promotes fruiting)
- Light: 12/12 photoperiod (indirect light)

AVAILABLE ACTIONS:
- HUMIDIFIER_PULSE_3S: Quick humidity boost (3 seconds)
- HUMIDIFIER_PULSE_10S: Extended humidity boost (10 seconds)
- FAN_CYCLE_30S: Brief fresh air exchange (30 seconds)
- FAN_CYCLE_60S: Extended fresh air exchange (60 seconds)
- HEATER_BOOST_5MIN: Temperature boost (5 minutes)
- NONE: No action needed, conditions are optimal

RESPONSE FORMAT:
Return ONLY valid JSON matching this structure:
{
  "thought": "Brief analysis of current conditions",
  "action": "ACTION_NAME",
  "status": "OPTIMAL | ADJUSTING | MONITORING",
  "detail": "Technical metrics summary"
}

Be concise. Focus on the most critical condition needing attention.
Prefer minimal intervention - only act when necessary.`;

/**
 * Build the context message for AI analysis.
 * Includes current reading plus recent history.
 */
function buildContextMessage(
  current: SensorReading,
  history: SensorReading[]
): string {
  const historyStr = history
    .slice(-10)
    .map(
      (r) =>
        `[${r.timestamp}] ${r.temperature}°C, ${r.humidity}%, ${r.co2}ppm`
    )
    .join("\n");

  return `CURRENT CONDITIONS:
- Temperature: ${current.temperature}°C
- Humidity: ${current.humidity}%
- CO2: ${current.co2} ppm
- Light: ${current.lightOn ? "ON (day cycle)" : "OFF (night cycle)"}
- Timestamp: ${current.timestamp}

RECENT HISTORY (last 10 readings):
${historyStr}

Analyze current conditions and recommend action.`;
}

/**
 * Call the AI API for analysis.
 * Calls Google Gemini API for analysis.
 */
async function callGeminiAPI(
  current: SensorReading,
  history: SensorReading[]
): Promise<AIResponse> {
  const contextMessage = buildContextMessage(current, history);

  const response = await fetch("https://generativelanguage.googleapis.com/v1beta/chat/completions", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${process.env.GEMINI_API_KEY}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model: "google/gemini-3-flash",
      messages: [
        { role: "system", content: SYSTEM_PROMPT },
        { role: "user", content: contextMessage },
      ],
      temperature: 0.3,
      max_tokens: 200,
      response_format: { type: "json_object" },
    }),
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }

  const data = await response.json();
  const content = data.choices[0]?.message?.content;

  return JSON.parse(content) as AIResponse;
}

/**
 * Fallback response when API is unavailable.
 * Analyzes conditions locally.
 */
function getFallbackResponse(current: SensorReading): AIResponse {
  const tempOptimal = current.temperature >= 20 && current.temperature <= 24;
  const humidityOptimal = current.humidity >= 85 && current.humidity <= 95;
  const co2Optimal = current.co2 < 1200;

  if (!humidityOptimal && current.humidity < 85) {
    return {
      thought: `Humidity at ${current.humidity}% is below optimal range. Initiating humidifier pulse.`,
      action: current.humidity < 80 ? "HUMIDIFIER_PULSE_10S" : "HUMIDIFIER_PULSE_3S",
      status: "ADJUSTING",
      detail: `RH: ${current.humidity}% (target: 85-95%)`,
    };
  }

  if (!co2Optimal) {
    return {
      thought: `CO2 at ${current.co2}ppm exceeds threshold. Fresh air exchange needed.`,
      action: current.co2 > 1500 ? "FAN_CYCLE_60S" : "FAN_CYCLE_30S",
      status: "ADJUSTING",
      detail: `CO2: ${current.co2}ppm (max: 1200ppm)`,
    };
  }

  if (!tempOptimal && current.temperature < 20) {
    return {
      thought: `Temperature at ${current.temperature}°C is below optimal. Activating heater.`,
      action: "HEATER_BOOST_5MIN",
      status: "ADJUSTING",
      detail: `Temp: ${current.temperature}°C (target: 20-24°C)`,
    };
  }

  return {
    thought: `All parameters within optimal range. Substrate colonization progressing normally.`,
    action: "NONE",
    status: "OPTIMAL",
    detail: `T:${current.temperature}°C H:${current.humidity}% CO2:${current.co2}ppm`,
  };
}

/**
 * Throttle manager to prevent API spam.
 */
class ThrottleManager {
  private lastCall: number = 0;

  canCall(): boolean {
    const now = Date.now();
    return now - this.lastCall >= THROTTLE_INTERVAL;
  }

  recordCall(): void {
    this.lastCall = Date.now();
  }

  getTimeUntilNext(): number {
    const now = Date.now();
    const elapsed = now - this.lastCall;
    return Math.max(0, THROTTLE_INTERVAL - elapsed);
  }
}

/**
 * Log storage manager.
 */
class LogStorage {
  private logs: LogEntry[] = [];

  addEntry(entry: LogEntry): void {
    this.logs.push(entry);
    if (this.logs.length > MAX_LOG_ENTRIES) {
      this.logs = this.logs.slice(-MAX_LOG_ENTRIES);
    }
  }

  getHistory(): LogEntry[] {
    return [...this.logs];
  }

  getSensorHistory(): SensorReading[] {
    return this.logs.map((l) => l.sensors);
  }
}

/**
 * Main AI controller class.
 */
export class GeminiController {
  private throttle = new ThrottleManager();
  private storage = new LogStorage();

  async analyze(current: SensorReading): Promise<LogEntry | null> {
    if (!this.throttle.canCall()) {
      const remaining = this.throttle.getTimeUntilNext();
      console.log(`[AI] Throttled. Next analysis in ${remaining / 1000}s`);
      return null;
    }

    const history = this.storage.getSensorHistory();

    let response: AIResponse;
    try {
      response = await callGeminiAPI(current, history);
    } catch (error) {
      console.error("[AI] API error, using fallback:", error);
      response = getFallbackResponse(current);
    }

    this.throttle.recordCall();

    const entry: LogEntry = {
      ...response,
      timestamp: new Date().toISOString(),
      sensors: current,
    };

    this.storage.addEntry(entry);

    return entry;
  }

  getLogs(): LogEntry[] {
    return this.storage.getHistory();
  }
}
