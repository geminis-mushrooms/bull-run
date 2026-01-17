/**
 * Sensor Dashboard Component
 * ==========================
 *
 * Real-time display of environmental conditions with
 * gauges, progress bars, and 24-hour history charts.
 */

import React, { useState, useEffect } from "react";

// Types
interface SensorData {
  temperature: number;
  humidity: number;
  co2: number;
  lightOn: boolean;
  lastUpdate: string;
}

interface HistoryPoint {
  value: number;
  timestamp: string;
}

// Configuration
const POLL_INTERVAL = 30_000; // 30 seconds

const RANGES = {
  temperature: { min: 15, max: 30, optimal: { min: 20, max: 24 } },
  humidity: { min: 60, max: 100, optimal: { min: 85, max: 95 } },
  co2: { min: 400, max: 2000, optimal: { min: 600, max: 1200 } },
};

/**
 * Gauge component for displaying a single metric.
 */
function Gauge({
  label,
  value,
  unit,
  min,
  max,
  optimalMin,
  optimalMax,
  color,
}: {
  label: string;
  value: number;
  unit: string;
  min: number;
  max: number;
  optimalMin: number;
  optimalMax: number;
  color: string;
}) {
  const percentage = ((value - min) / (max - min)) * 100;
  const isOptimal = value >= optimalMin && value <= optimalMax;

  return (
    <div className="gauge-container">
      <div className="gauge-header">
        <span className="gauge-label">{label}</span>
        <span className={`gauge-value ${isOptimal ? "optimal" : "warning"}`}>
          {value.toFixed(1)}
          {unit}
        </span>
      </div>

      <div className="gauge-bar">
        <div
          className="gauge-fill"
          style={{
            width: `${Math.min(100, Math.max(0, percentage))}%`,
            backgroundColor: color,
          }}
        />
        {/* Optimal range indicator */}
        <div
          className="gauge-optimal-range"
          style={{
            left: `${((optimalMin - min) / (max - min)) * 100}%`,
            width: `${((optimalMax - optimalMin) / (max - min)) * 100}%`,
          }}
        />
      </div>

      <div className="gauge-labels">
        <span>{min}</span>
        <span>{max}</span>
      </div>
    </div>
  );
}

/**
 * Mini chart showing 24-hour history.
 */
function MiniChart({
  data,
  color,
  height = 40,
}: {
  data: HistoryPoint[];
  color: string;
  height?: number;
}) {
  if (data.length === 0) return null;

  const values = data.map((d) => d.value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  return (
    <div className="mini-chart" style={{ height }}>
      {data.slice(-24).map((point, i) => {
        const barHeight = ((point.value - min) / range) * 100;
        return (
          <div
            key={i}
            className="chart-bar"
            style={{
              height: `${Math.max(5, barHeight)}%`,
              backgroundColor: color,
            }}
            title={`${point.value.toFixed(1)} at ${point.timestamp}`}
          />
        );
      })}
    </div>
  );
}

/**
 * Light status indicator.
 */
function LightIndicator({ isOn }: { isOn: boolean }) {
  return (
    <div className={`light-indicator ${isOn ? "on" : "off"}`}>
      <div className="light-icon">{isOn ? "☀️" : "🌙"}</div>
      <span>{isOn ? "Day Cycle" : "Night Cycle"}</span>
    </div>
  );
}

/**
 * Main sensor dashboard component.
 */
export default function SensorDashboard() {
  const [sensors, setSensors] = useState<SensorData | null>(null);
  const [history, setHistory] = useState<{
    temperature: HistoryPoint[];
    humidity: HistoryPoint[];
    co2: HistoryPoint[];
  }>({
    temperature: [],
    humidity: [],
    co2: [],
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Fetch sensor data
  const fetchSensors = async () => {
    try {
      const response = await fetch("/api/gemini");
      if (!response.ok) throw new Error("Failed to fetch");

      const data = await response.json();
      setSensors(data.sensors);

      // Update history
      if (data.sensors) {
        const timestamp = new Date().toLocaleTimeString();
        setHistory((prev) => ({
          temperature: [
            ...prev.temperature.slice(-23),
            { value: data.sensors.temperature, timestamp },
          ],
          humidity: [
            ...prev.humidity.slice(-23),
            { value: data.sensors.humidity, timestamp },
          ],
          co2: [
            ...prev.co2.slice(-23),
            { value: data.sensors.co2, timestamp },
          ],
        }));
      }

      setError(null);
    } catch (err) {
      setError("Failed to fetch sensor data");
    } finally {
      setLoading(false);
    }
  };

  // Poll for updates
  useEffect(() => {
    fetchSensors();
    const interval = setInterval(fetchSensors, POLL_INTERVAL);
    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="dashboard-loading">Loading sensors...</div>;
  }

  if (error) {
    return <div className="dashboard-error">{error}</div>;
  }

  if (!sensors) {
    return <div className="dashboard-empty">No sensor data available</div>;
  }

  return (
    <div className="sensor-dashboard">
      <h2>Environmental Conditions</h2>

      <div className="sensor-grid">
        {/* Temperature */}
        <div className="sensor-card">
          <Gauge
            label="Temperature"
            value={sensors.temperature}
            unit="°C"
            min={RANGES.temperature.min}
            max={RANGES.temperature.max}
            optimalMin={RANGES.temperature.optimal.min}
            optimalMax={RANGES.temperature.optimal.max}
            color="#d4a574"
          />
          <MiniChart data={history.temperature} color="#d4a574" />
        </div>

        {/* Humidity */}
        <div className="sensor-card">
          <Gauge
            label="Humidity"
            value={sensors.humidity}
            unit="%"
            min={RANGES.humidity.min}
            max={RANGES.humidity.max}
            optimalMin={RANGES.humidity.optimal.min}
            optimalMax={RANGES.humidity.optimal.max}
            color="#7dd3fc"
          />
          <MiniChart data={history.humidity} color="#7dd3fc" />
        </div>

        {/* CO2 */}
        <div className="sensor-card">
          <Gauge
            label="CO₂"
            value={sensors.co2}
            unit=" ppm"
            min={RANGES.co2.min}
            max={RANGES.co2.max}
            optimalMin={RANGES.co2.optimal.min}
            optimalMax={RANGES.co2.optimal.max}
            color="#86efac"
          />
          <MiniChart data={history.co2} color="#86efac" />
        </div>

        {/* Light Status */}
        <div className="sensor-card">
          <LightIndicator isOn={sensors.lightOn} />
        </div>
      </div>

      <div className="last-update">
        Last updated: {new Date(sensors.lastUpdate).toLocaleString()}
      </div>
    </div>
  );
}

/**
 * CSS Styles (would normally be in a separate file)
 */
const styles = `
.sensor-dashboard {
  padding: 1.5rem;
  background: #161616;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.06);
}

.sensor-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  margin-top: 1rem;
}

.sensor-card {
  padding: 1rem;
  background: #1a1a1a;
  border-radius: 8px;
  border: 1px solid rgba(255, 255, 255, 0.04);
}

.gauge-container {
  margin-bottom: 0.5rem;
}

.gauge-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}

.gauge-label {
  color: #a8a29e;
  font-size: 0.875rem;
}

.gauge-value {
  font-family: 'IBM Plex Mono', monospace;
  font-weight: 600;
}

.gauge-value.optimal {
  color: #86efac;
}

.gauge-value.warning {
  color: #fbbf24;
}

.gauge-bar {
  position: relative;
  height: 8px;
  background: #2a2a2a;
  border-radius: 4px;
  overflow: hidden;
}

.gauge-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.gauge-optimal-range {
  position: absolute;
  top: 0;
  height: 100%;
  background: rgba(255, 255, 255, 0.1);
  pointer-events: none;
}

.gauge-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #6b6560;
  margin-top: 0.25rem;
}

.mini-chart {
  display: flex;
  align-items: flex-end;
  gap: 2px;
  margin-top: 0.5rem;
}

.chart-bar {
  flex: 1;
  min-width: 4px;
  border-radius: 2px 2px 0 0;
  opacity: 0.7;
  transition: opacity 0.2s;
}

.chart-bar:hover {
  opacity: 1;
}

.light-indicator {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 80px;
}

.light-icon {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.light-indicator span {
  color: #a8a29e;
  font-size: 0.875rem;
}

.last-update {
  margin-top: 1rem;
  text-align: center;
  color: #6b6560;
  font-size: 0.75rem;
}
`;
