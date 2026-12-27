#!/usr/bin/env python3
"""Fail-safe, zone-based irrigation controller for Raspberry Pi or simulation.

Hardware target: Raspberry Pi + ADS1115 + BME280 + GPIO relay inputs.
The default simulator uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import signal
import statistics
import threading
import time
from datetime import date
from pathlib import Path

import advisor


LOG = logging.getLogger("farm")


class SimHardware:
    """Small local simulation that exercises the real irrigation controller."""

    def __init__(self, config: dict):
        self.config = config
        self.hw = config["hardware"]
        self.zone_by_channel = {}
        self.moisture = {}
        for zone in config["zones"]:
            self.moisture[zone["id"]] = zone.get("simulation_start_pct", 27.0)
            for sensor in zone["soil_sensors"]:
                self.zone_by_channel[sensor["channel"]] = (zone, sensor)
        self.active_valve = None
        self.pump_on = False
        self.rain_wet = False
        self.tank_low = False
        self._pulse_total = 0
        self._sim_litres = 0.0
        self._last_update = time.monotonic()

    def _update_flow(self):
        now = time.monotonic()
        elapsed = now - self._last_update
        self._last_update = now
        if self.pump_on and self.active_valve:
            scale = self.config["control"].get("simulation_time_scale", 30.0)
            flow_lpm = self.hw.get("simulation_flow_lpm", 4.0)
            self._sim_litres += flow_lpm * scale * elapsed / 60.0
            self._pulse_total = int(self._sim_litres * self.hw["flow_pulses_per_litre"])

    def soil_voltage(self, channel: int) -> float:
        self._update_flow()
        zone, sensor = self.zone_by_channel[channel]
        pct = max(0.0, min(100.0, self.moisture[zone["id"]] + random.uniform(-0.7, 0.7)))
        return sensor["dry_voltage"] + (sensor["wet_voltage"] - sensor["dry_voltage"]) * pct / 100.0

    def environment(self):
        return {"temperature_c": 24.0, "humidity_pct": 55.0}

    def is_raining(self) -> bool:
        return self.rain_wet

    def is_tank_low(self) -> bool:
        return self.tank_low

    def flow_pulses(self) -> int:
        self._update_flow()
        return self._pulse_total

    def open_valve(self, zone_id: str):
        self.active_valve = zone_id
        self._last_update = time.monotonic()
        LOG.info("SIM: valve %s open", zone_id)

    def close_valve(self, zone_id: str):
        self._update_flow()
        if self.active_valve == zone_id:
            self.active_valve = None
        LOG.info("SIM: valve %s closed", zone_id)

    def start_pump(self):
        self.pump_on = True
        self._last_update = time.monotonic()
        LOG.info("SIM: pump on")

    def stop_pump(self):
        self._update_flow()
        self.pump_on = False
        LOG.info("SIM: pump off")

    def cleanup(self):
        self.pump_on = False
        self.active_valve = None


class PiHardware:
    """Raspberry Pi hardware adapter. GPIO outputs default to OFF at startup."""

    def __init__(self, config: dict):
        try:
            import board
            import adafruit_ads1x15.ads1115 as ADS
            from adafruit_ads1x15.analog_in import AnalogIn
            import adafruit_bme280.basic as bme280
            from gpiozero import Button, OutputDevice
        except ImportError as exc:
            raise RuntimeError(
                "Pi libraries missing. Install requirements.txt in the Pi environment."
            ) from exc

        self.hw = config["hardware"]
        self._flow_lock = threading.Lock()
        self._flow_total = 0
        self.i2c = board.I2C()
        self.ads = ADS.ADS1115(self.i2c, address=int(self.hw.get("adc_address", "0x48"), 0))
        pins = (ADS.P0, ADS.P1, ADS.P2, ADS.P3)
        self.channels = [AnalogIn(self.ads, pin) for pin in pins]
        self.bme = bme280.Adafruit_BME280_I2C(
            self.i2c, address=int(self.hw.get("bme280_address", "0x76"), 0)
        )

        active_high = not self.hw.get("relay_active_low", True)
        self.pump = OutputDevice(
            self.hw["pump_gpio"], active_high=active_high, initial_value=False
        )
        self.valves = {
            zone_id: OutputDevice(pin, active_high=active_high, initial_value=False)
            for zone_id, pin in self.hw["valve_gpio"].items()
        }
        # Rain module and tank switch pull their GPIO to ground when active.
        self.rain = Button(self.hw["rain_gpio"], pull_up=True, bounce_time=0.05)
        self.tank = Button(self.hw["tank_low_gpio"], pull_up=True, bounce_time=0.05)
        # Hall flow sensor output is open-collector; use the Pi's 3.3 V pull-up.
        self.flow = Button(self.hw["flow_gpio"], pull_up=True, bounce_time=None)
        self.flow.when_pressed = self._count_flow

    def _count_flow(self):
        with self._flow_lock:
            self._flow_total += 1

    def soil_voltage(self, channel: int) -> float:
        return float(self.channels[channel].voltage)

    def environment(self):
        try:
            return {
                "temperature_c": float(self.bme.temperature),
                "humidity_pct": float(self.bme.relative_humidity),
            }
        except Exception as exc:
            LOG.warning("BME280 read failed: %s", exc)
            return {}

    def is_raining(self) -> bool:
        return self.rain.is_pressed

    def is_tank_low(self) -> bool:
        return self.tank.is_pressed

    def flow_pulses(self) -> int:
        with self._flow_lock:
            return self._flow_total

    def open_valve(self, zone_id: str):
        self.valves[zone_id].on()

    def close_valve(self, zone_id: str):
        self.valves[zone_id].off()

    def start_pump(self):
        self.pump.on()

    def stop_pump(self):
        self.pump.off()

    def cleanup(self):
        self.pump.off()
        for valve in self.valves.values():
            valve.off()
        for device in [self.pump, *self.valves.values(), self.rain, self.tank, self.flow]:
            device.close()


class FarmController:
    def __init__(self, config: dict, hardware, state_path: Path):
        self.config = config
        self.hw = hardware
        self.control = config["control"]
        self.state_path = state_path
        self.last_watered = {zone["id"]: float("-inf") for zone in config["zones"]}
        self.usage = self._load_usage()
        self.faulted_zones = set()
        self.use_ai = False

    def _load_usage(self):
        today = date.today().isoformat()
        if not self.state_path.exists():
            return {"date": today, "litres": {}}
        try:
            saved = json.loads(self.state_path.read_text())
            if not isinstance(saved.get("litres"), dict) or not saved.get("date"):
                raise ValueError("missing date/litres fields")
            if saved["date"] != today:
                return {"date": today, "litres": {}}
            return saved
        except Exception as exc:
            # Refuse to water if persisted daily limits cannot be trusted.
            raise RuntimeError(f"Cannot read irrigation state {self.state_path}: {exc}") from exc

    def _save_usage(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
        temp_path.write_text(json.dumps(self.usage, indent=2) + "\n")
        os.replace(temp_path, self.state_path)

    @staticmethod
    def _moisture_pct(voltage: float, dry_voltage: float, wet_voltage: float) -> float:
        span = wet_voltage - dry_voltage
        if abs(span) < 0.05:
            raise ValueError("dry and wet calibration voltages are too close")
        return max(0.0, min(100.0, (voltage - dry_voltage) * 100.0 / span))

    def _zone_readings(self, zone: dict):
        readings = []
        for sensor in zone["soil_sensors"]:
            try:
                voltage = self.hw.soil_voltage(sensor["channel"])
                low, high = sorted((sensor["dry_voltage"], sensor["wet_voltage"]))
                if not low - 0.25 <= voltage <= high + 0.25:
                    raise ValueError(f"{voltage:.2f} V is outside calibration")
                readings.append(
                    self._moisture_pct(voltage, sensor["dry_voltage"], sensor["wet_voltage"])
                )
            except Exception as exc:
                LOG.error("%s moisture sensor ch%d failed: %s", zone["id"], sensor["channel"], exc)
        return readings

    def _used_today(self, zone_id: str) -> float:
        return float(self.usage["litres"].get(zone_id, 0.0))

    def _water_zone(self, zone: dict, target_litres: float):
        zone_id = zone["id"]
        pulses_per_litre = float(self.config["hardware"]["flow_pulses_per_litre"])
        target_pulses = max(1, int(target_litres * pulses_per_litre))
        max_seconds = float(self.control["max_pulse_seconds"])
        no_flow_seconds = float(self.control["no_flow_seconds"])
        start_pulses = self.hw.flow_pulses()
        last_pulse_at = time.monotonic()
        self.hw.open_valve(zone_id)
        time.sleep(float(self.control.get("valve_settle_seconds", 0.5)))
        try:
            if self.hw.is_tank_low() or self.hw.is_raining():
                LOG.warning("Safety interlock changed before pump start; skipping %s", zone_id)
                return
            self.hw.start_pump()
            started_at = time.monotonic()
            previous_pulses = start_pulses
            while True:
                now = time.monotonic()
                if self.hw.is_tank_low():
                    LOG.warning("Tank low: pulse stopped")
                    break
                if self.hw.is_raining():
                    LOG.info("Rain: pulse stopped")
                    break
                pulses = self.hw.flow_pulses()
                if pulses != previous_pulses:
                    last_pulse_at = now
                    previous_pulses = pulses
                delivered = pulses - start_pulses
                if delivered >= target_pulses:
                    break
                if now - started_at > max_seconds:
                    raise RuntimeError("maximum pump run time exceeded")
                if now - started_at > no_flow_seconds and now - last_pulse_at > no_flow_seconds:
                    raise RuntimeError("no flow pulses; check pump, filter, valve and flow sensor")
                time.sleep(0.2)
        except Exception as exc:
            self.faulted_zones.add(zone_id)
            LOG.error("%s irrigation stopped and latched off: %s", zone_id, exc)
        finally:
            self.hw.stop_pump()
            self.hw.close_valve(zone_id)

            delivered_pulses = max(0, self.hw.flow_pulses() - start_pulses)
            delivered_litres = delivered_pulses / pulses_per_litre
            if delivered_litres > 0:
                self.usage["litres"][zone_id] = round(self._used_today(zone_id) + delivered_litres, 3)
                self._save_usage()
                self.last_watered[zone_id] = time.monotonic()
                LOG.info("%s delivered %.2f L (today %.2f L)", zone_id, delivered_litres, self._used_today(zone_id))
            if zone_id not in self.faulted_zones and delivered_litres == 0:
                LOG.warning("%s pulse ended without measured water; no volume recorded", zone_id)


    def step(self):
        today = date.today().isoformat()
        if self.usage["date"] != today:
            self.usage = {"date": today, "litres": {}}
        env = self.hw.environment()
        if env:
            LOG.info("air %.1f C, RH %.0f%%", env["temperature_c"], env["humidity_pct"])
        if self.hw.is_tank_low():
            LOG.warning("Tank low: all irrigation paused")
            return
        if self.hw.is_raining():
            LOG.info("Rain detected: irrigation paused")
            return

        for zone in self.config["zones"]:
            zone_id = zone["id"]
            if zone_id in self.faulted_zones:
                LOG.error("%s is fault-latched; inspect hardware and restart controller to clear", zone_id)
                continue
            if time.monotonic() - self.last_watered[zone_id] < self.control["soak_seconds"]:
                LOG.info("%s in soak interval", zone_id)
                continue
            readings = self._zone_readings(zone)
            required = int(zone.get("minimum_valid_sensors", 2))
            if len(readings) < required:
                LOG.error("%s has %d/%d valid moisture probes; watering blocked", zone_id, len(readings), required)
                continue
            mean_pct = statistics.mean(readings)
            dry_votes = sum(value <= zone["start_pct"] for value in readings)
            votes_needed = int(zone.get("dry_votes_needed", required))
            LOG.info("%s probes %s%%, average %.1f%%; dry votes %d/%d", zone_id,
                     ", ".join(f"{value:.1f}" for value in readings), mean_pct,
                     dry_votes, votes_needed)
            if dry_votes < votes_needed:
                continue

            need_pct = max(0.0, zone["stop_pct"] - mean_pct)
            target = max(zone["minimum_pulse_litres"], need_pct * zone["litres_per_pct"])
            target = min(target, zone["maximum_pulse_litres"])
            budget_left = max(0.0, zone["maximum_litres_per_day"] - self._used_today(zone_id))
            target = min(target, budget_left)
            if target < zone["minimum_pulse_litres"]:
                LOG.warning("%s daily water budget exhausted", zone_id)
                continue
            if self.use_ai and mean_pct > self.control.get("critical_pct", 26):
                factor, reason = advisor.water_factor({
                    "moisture_pct": round(mean_pct, 1), "start_pct": zone["start_pct"],
                    "planned_litres": round(target, 2), **env})
                LOG.info("%s AI factor %.2f: %s", zone_id, factor, reason)
                target *= factor
                if target < zone["minimum_pulse_litres"]:
                    self.last_watered[zone_id] = time.monotonic()  # wait before asking again
                    continue
            LOG.info("%s needs a %.2f L pulse", zone_id, target)
            self._water_zone(zone, target)
            break  # One shared pump: serve at most one zone per control pass.


def load_config(path: Path) -> dict:
    config = json.loads(path.read_text())
    if not config.get("zones"):
        raise ValueError("config must include at least one zone")
    ids = [zone["id"] for zone in config["zones"]]
    if len(ids) != len(set(ids)):
        raise ValueError("zone IDs must be unique")
    channels = [sensor["channel"] for zone in config["zones"] for sensor in zone["soil_sensors"]]
    if any(channel not in range(4) for channel in channels):
        raise ValueError("ADS1115 channel numbers must be 0, 1, 2 or 3")
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--simulate", action="store_true", help="run safe software-only simulation")
    parser.add_argument("--cycles", type=int, default=0, help="stop after N control passes; 0 runs forever")
    parser.add_argument("--state", type=Path, help="override persistent daily-water state file")
    parser.add_argument("--ai", action="store_true", help="let Groq reduce or skip pulses")
    args = parser.parse_args()
    # "systemctl stop" must switch outputs off like Ctrl+C does
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config(args.config)
    state_path = args.state or Path(config.get("state_file", "state.json"))
    if not state_path.is_absolute():
        state_path = args.config.parent / state_path

    hardware = SimHardware(config) if args.simulate else PiHardware(config)
    controller = FarmController(config, hardware, state_path)
    LOG.info("controller started in %s mode; state=%s", "simulation" if args.simulate else "hardware", state_path)
    controller.use_ai = args.ai
    count = 0
    try:
        while args.cycles == 0 or count < args.cycles:
            controller.step()
            count += 1
            if args.cycles == 0 or count < args.cycles:
                time.sleep(float(controller.control["sample_seconds"]))
    except KeyboardInterrupt:
        LOG.info("shutdown requested")
    finally:
        hardware.cleanup()
        LOG.info("all outputs switched off")


if __name__ == "__main__":
    main()
