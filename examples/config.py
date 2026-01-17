"""
Configuration Module
====================

Centralized configuration for the cultivation system.
All environment-specific values are loaded from .env file.
"""

import os
from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class IngestConfig:
    """RTMP ingest configuration."""

    # Video output
    RESOLUTION: Tuple[int, int] = (1280, 720)
    FPS: int = 24
    BITRATE: str = "2500k"

    # Webcam
    DEVICE: int = 0  # /dev/video0


@dataclass(frozen=True)
class SensorConfig:
    """Sensor reading configuration."""

    # Optimal cultivation ranges
    TEMP_MIN: float = 18.0
    TEMP_MAX: float = 24.0
    TEMP_OPTIMAL: float = 22.0

    HUMIDITY_MIN: float = 85.0
    HUMIDITY_MAX: float = 95.0
    HUMIDITY_OPTIMAL: float = 90.0

    CO2_MIN: int = 400
    CO2_MAX: int = 1200
    CO2_ALERT: int = 1500

    # Photoperiod (12/12)
    LIGHT_ON_HOUR: int = 6
    LIGHT_OFF_HOUR: int = 18

    # Sensor smoothing
    LERP_FACTOR: float = 0.1  # Smooth value transitions


@dataclass(frozen=True)
class APIConfig:
    """API and throttling configuration."""

    # Gemini AI
    AI_THROTTLE_MS: int = 120_000  # 2 minutes between analyses
    AI_MAX_TOKENS: int = 200
    AI_TEMPERATURE: float = 0.3

    # Storage
    MAX_LOG_ENTRIES: int = 100
    SENSOR_POLL_INTERVAL: int = 30_000  # 30 seconds


@dataclass(frozen=True)
class HardwareConfig:
    """GPIO and hardware pin configuration."""

    # DHT22 Temperature/Humidity sensor
    DHT_PIN: int = 4

    # Relay outputs
    HUMIDIFIER_PIN: int = 17
    FAN_PIN: int = 27
    HEATER_PIN: int = 22

    # MH-Z19B CO2 sensor (UART)
    CO2_SERIAL_PORT: str = "/dev/ttyAMA0"
    CO2_BAUD_RATE: int = 9600


class Environment:
    """
    Environment variable loader.

    All secrets and deployment-specific values come from here.
    """

    @staticmethod
    def get_rtmp_url() -> str:
        """RTMP ingest URL (e.g., Cloudflare, BunnyCDN)."""
        return os.getenv("RTMP_URL", "rtmp://localhost/live")

    @staticmethod
    def get_stream_key() -> str:
        """RTMP stream key (secret)."""
        return os.getenv("STREAM_KEY", "")

    @staticmethod
    def get_api_key() -> str:
        """Google Gemini API key."""
        return os.getenv("GEMINI_API_KEY", "")

    @staticmethod
    def get_data_dir() -> str:
        """Directory for persistent data storage."""
        return os.getenv("DATA_DIR", "/tmp/shrooms")


    @staticmethod
    def is_production() -> bool:
        """Check if running in production environment."""
        return os.getenv("RAILWAY_ENVIRONMENT") == "production"


# Control action definitions
CONTROL_ACTIONS = {
    "HUMIDIFIER_PULSE_3S": {
        "pin": HardwareConfig.HUMIDIFIER_PIN,
        "duration": 3,
        "description": "Quick humidity boost",
    },
    "HUMIDIFIER_PULSE_10S": {
        "pin": HardwareConfig.HUMIDIFIER_PIN,
        "duration": 10,
        "description": "Extended humidity boost",
    },
    "FAN_CYCLE_30S": {
        "pin": HardwareConfig.FAN_PIN,
        "duration": 30,
        "description": "Brief fresh air exchange",
    },
    "FAN_CYCLE_60S": {
        "pin": HardwareConfig.FAN_PIN,
        "duration": 60,
        "description": "Extended fresh air exchange",
    },
    "HEATER_BOOST_5MIN": {
        "pin": HardwareConfig.HEATER_PIN,
        "duration": 300,
        "description": "Temperature correction",
    },
    "NONE": {
        "pin": None,
        "duration": 0,
        "description": "No action needed",
    },
}


# Example .env file template
ENV_TEMPLATE = """
# Shrooms Configuration
# Copy this to .env and fill in your values

# Streaming
RTMP_URL=rtmp://live.cloudflare.com/live
STREAM_KEY=your-stream-key-here

# AI
GEMINI_API_KEY=your-gemini-api-key-here

# Storage
DATA_DIR=/tmp/shrooms

# Optional
RAILWAY_ENVIRONMENT=development
""".strip()


if __name__ == "__main__":
    print("Ingest Config:")
    print(f"  Resolution: {IngestConfig.RESOLUTION}")
    print(f"  FPS: {IngestConfig.FPS}")
    print(f"  Bitrate: {IngestConfig.BITRATE}")

    print("\nSensor Config:")
    print(f"  Temperature: {SensorConfig.TEMP_MIN}-{SensorConfig.TEMP_MAX}°C")
    print(f"  Humidity: {SensorConfig.HUMIDITY_MIN}-{SensorConfig.HUMIDITY_MAX}%")
    print(f"  CO2 Max: {SensorConfig.CO2_MAX} ppm")

    print("\nHardware Pins:")
    print(f"  DHT22: GPIO {HardwareConfig.DHT_PIN}")
    print(f"  Humidifier: GPIO {HardwareConfig.HUMIDIFIER_PIN}")
    print(f"  Fan: GPIO {HardwareConfig.FAN_PIN}")
    print(f"  Heater: GPIO {HardwareConfig.HEATER_PIN}")

    print("\nControl Actions:")
    for name, config in CONTROL_ACTIONS.items():
        print(f"  {name}: {config['description']}")
