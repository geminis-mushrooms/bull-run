"""
Sensor Reading Module
=====================

Environmental sensor interface for the autonomous cultivation system.

Hardware:
- DHT22: Temperature & Humidity (GPIO 4)
- MH-Z19B: CO2 sensor (UART)
- Relay Module: Control outputs (GPIO 17, 27, 22)
"""

import time
from dataclasses import dataclass
from typing import Optional
from datetime import datetime

import board
import adafruit_dht
import serial


@dataclass
class SensorReading:
    """Represents a single sensor snapshot."""
    temperature: float  # Celsius
    humidity: float     # Percentage
    co2: int           # PPM
    light_on: bool     # Photoperiod state
    timestamp: str     # ISO format


class SensorHub:
    """
    Central hub for reading all environmental sensors.

    Implements smooth value transitions using linear interpolation
    to avoid jarring sensor noise in the dashboard.
    """

    # Optimal cultivation ranges
    TEMP_RANGE = (18.0, 24.0)      # Fruiting temperature
    HUMIDITY_RANGE = (85.0, 95.0)  # High for pinning
    CO2_RANGE = (600, 1200)        # Fresh air threshold

    # Photoperiod schedule (12/12)
    LIGHT_ON_HOUR = 6
    LIGHT_OFF_HOUR = 18

    def __init__(self):
        self._last_reading: Optional[SensorReading] = None
        self._dht = adafruit_dht.DHT22(board.D4)
        self._co2_serial = serial.Serial('/dev/ttyAMA0', 9600, timeout=1)

    def read_temperature(self) -> float:
        """
        Read temperature from DHT22 sensor.

        Uses lerp (linear interpolation) for smooth drift:
        current = current + (target - current) * factor
        """
        try:
            raw_temp = self._dht.temperature
            if self._last_reading:
                lerp_factor = 0.1
                current = self._last_reading.temperature
                return current + (raw_temp - current) * lerp_factor
            return raw_temp
        except RuntimeError:
            # DHT22 occasionally fails, return last known value
            return self._last_reading.temperature if self._last_reading else 21.0

    def read_humidity(self) -> float:
        """
        Read humidity from DHT22 sensor.

        High humidity (85-95%) is critical for pinning phase.
        """
        try:
            raw_humidity = self._dht.humidity
            if self._last_reading:
                lerp_factor = 0.1
                current = self._last_reading.humidity
                return current + (raw_humidity - current) * lerp_factor
            return raw_humidity
        except RuntimeError:
            return self._last_reading.humidity if self._last_reading else 90.0

    def read_co2(self) -> int:
        """
        Read CO2 level from MH-Z19B via UART.

        CO2 above 1200ppm indicates need for fresh air exchange.
        """
        # MH-Z19B read command
        self._co2_serial.write(b'\xff\x01\x86\x00\x00\x00\x00\x00\x79')
        response = self._co2_serial.read(9)

        if len(response) == 9 and response[0] == 0xff and response[1] == 0x86:
            co2_value = (response[2] << 8) + response[3]
            if self._last_reading:
                lerp_factor = 0.1
                current = self._last_reading.co2
                return int(current + (co2_value - current) * lerp_factor)
            return co2_value

        return self._last_reading.co2 if self._last_reading else 800

    def get_light_state(self) -> bool:
        """
        Determine light state based on 12/12 photoperiod.

        Lights on: 06:00 - 18:00
        Lights off: 18:00 - 06:00
        """
        current_hour = datetime.now().hour
        return self.LIGHT_ON_HOUR <= current_hour < self.LIGHT_OFF_HOUR

    def read_all(self) -> SensorReading:
        """
        Perform complete sensor read cycle.

        Returns a timestamped snapshot of all environmental conditions.
        """
        reading = SensorReading(
            temperature=round(self.read_temperature(), 1),
            humidity=round(self.read_humidity(), 1),
            co2=self.read_co2(),
            light_on=self.get_light_state(),
            timestamp=datetime.now().isoformat()
        )

        self._last_reading = reading
        return reading


class ControlRelay:
    """
    GPIO relay controller for environmental actuators.

    Pins:
    - GPIO 17: Humidifier
    - GPIO 27: Fan (FAE)
    - GPIO 22: Heater
    """

    HUMIDIFIER_PIN = 17
    FAN_PIN = 27
    HEATER_PIN = 22

    def __init__(self):
        import RPi.GPIO as GPIO
        self.GPIO = GPIO
        GPIO.setmode(GPIO.BCM)
        GPIO.setup([17, 27, 22], GPIO.OUT, initial=GPIO.LOW)

    def humidifier_pulse(self, duration: int):
        """Pulse humidifier for specified seconds."""
        print(f"[RELAY] Humidifier ON for {duration}s")
        self.GPIO.output(self.HUMIDIFIER_PIN, self.GPIO.HIGH)
        time.sleep(duration)
        self.GPIO.output(self.HUMIDIFIER_PIN, self.GPIO.LOW)
        print("[RELAY] Humidifier OFF")

    def fan_cycle(self, duration: int):
        """Run FAE fan for specified seconds."""
        print(f"[RELAY] Fan ON for {duration}s")
        self.GPIO.output(self.FAN_PIN, self.GPIO.HIGH)
        time.sleep(duration)
        self.GPIO.output(self.FAN_PIN, self.GPIO.LOW)
        print("[RELAY] Fan OFF")

    def heater_boost(self, duration: int):
        """Activate heater for specified seconds."""
        print(f"[RELAY] Heater ON for {duration}s")
        self.GPIO.output(self.HEATER_PIN, self.GPIO.HIGH)
        time.sleep(duration)
        self.GPIO.output(self.HEATER_PIN, self.GPIO.LOW)
        print("[RELAY] Heater OFF")


def execute_action(action: str, relay: ControlRelay):
    """
    Execute a control action from the AI system.

    Actions are string commands returned by Gemini.
    """
    actions = {
        "HUMIDIFIER_PULSE_3S": lambda: relay.humidifier_pulse(3),
        "HUMIDIFIER_PULSE_10S": lambda: relay.humidifier_pulse(10),
        "FAN_CYCLE_30S": lambda: relay.fan_cycle(30),
        "FAN_CYCLE_60S": lambda: relay.fan_cycle(60),
        "HEATER_BOOST_5MIN": lambda: relay.heater_boost(300),
        "NONE": lambda: print("[RELAY] No action needed"),
    }

    if action in actions:
        actions[action]()
    else:
        print(f"[RELAY] Unknown action: {action}")


if __name__ == "__main__":
    hub = SensorHub()
    relay = ControlRelay()

    print("Starting sensor monitoring loop...\n")

    while True:
        reading = hub.read_all()

        print(f"[{reading.timestamp}]")
        print(f"  Temperature: {reading.temperature}°C")
        print(f"  Humidity:    {reading.humidity}%")
        print(f"  CO2:         {reading.co2} ppm")
        print(f"  Light:       {'ON' if reading.light_on else 'OFF'}")
        print()

        # Trigger humidifier if humidity drops
        if reading.humidity < 88:
            execute_action("HUMIDIFIER_PULSE_3S", relay)

        time.sleep(30)
