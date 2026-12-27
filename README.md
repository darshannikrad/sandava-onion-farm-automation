# Sandava onion automation pilot

This folder contains an interactive training simulation, a two-zone irrigation controller example, the system design and a full itemized planning budget for a 0.10-acre onion plot in Sandava/Athwad, Ahilyanagar, Maharashtra. It covers Kharif and Rabi cycles and assumes no existing pump, tank, drip or controls.

## Start the visible simulator

Open `farm_simulator.html` in Chrome, Safari or Firefox. It is a self-contained local web page; it does not require a server, login or Internet connection. The controls let you switch crop season and crop stage, adjust air and soil parameters, introduce rain or a sensor fault, run automatic irrigation and see recipe-based fertilizer injection, flow, tank level, alerts and event logs.

If your browser does not open local HTML files directly, run `python3 -m http.server 8765 --bind 127.0.0.1` in this folder and open `http://127.0.0.1:8765/farm_simulator.html`. Stop the server with Ctrl+C when you are done.

The simulator uses invented example values to demonstrate decision flow. It is not connected to field equipment, a weather feed or live farm data. Soil-moisture indexes, dose amounts and limits are demonstration values, not crop prescriptions.

## Python irrigation controller example

The Python controller uses two moisture readings per zone, a rain input, low-tank input and metered irrigation pulses. It includes a safe software simulation and a Raspberry Pi hardware adapter.

Simulation on Python 3.10+ (standard library only):

```bash
python3 farm_controller.py --simulate --cycles 1 --state /tmp/farm-sim-state.json
```

The supplied `config.json` contains illustrative pins and calibration voltages. Calibrate every installed probe in the actual field soil and verify each flow meter against a known volume before enabling hardware. The example controls irrigation only. It does **not** physically control the fertilizer pumps or the weather station and must not be mistaken for a fully commissioned turnkey system.

## Optional Groq advisor and photo review

`advisor.py` uses Groq only when you explicitly run photo analysis or start the controller with `--ai`. The AI can reduce or skip a planned irrigation pulse; it cannot increase the rule-based target. On an API error, the controller falls back to the normal rule-based pulse. Photo analysis sends the selected image to Groq.

Set the key in your local terminal environment; do not paste it into Python files or commit it:

```bash
export GROQ_API_KEY='your_rotated_groq_key'
python3 farm_controller.py --simulate --ai --cycles 1 --state /tmp/farm-ai-sim-state.json
python3 advisor.py photo /path/to/onion-leaf.jpg
```

The `--ai` option is optional. The visual simulator does not need an API key.

Pi dependencies are listed in `requirements.txt`. The hardware example targets Raspberry Pi GPIO plus ADS1115 and BME280 devices. Pin polarity, signal levels, contactor ratings and wiring need to be reviewed against actual parts. Do not connect a motor or mains load directly to GPIO; have a qualified electrician wire rated protection and contactors.

## Design and cost

- `system_design.md` explains crop calendars, sensors, control policy, architecture, safety and commissioning.
- `cost_estimate_0.10acre.csv` lists every one-time and seasonal cost line. Its planning totals are ₹1,79,500 one-time, ₹19,800 for Rabi and ₹24,300 for Kharif, or ₹2,23,600 for the first year with both crop cycles.
- `farm_automation_presentation.pdf` is the presentation version of the design and cost estimate.

The estimate assumes an existing usable water source and electricity at the plot edge. It excludes a new well/borewell, pond, long pipeline, transformer, solar array, land rent, insurance and pesticide treatments. It is an estimate, not a vendor quote. A site survey and local quotes are required before purchase.

## Before a real crop

Get a recognized soil and irrigation-water lab report. Ask the local KVK/MPKV advisor or authorized onion agronomist to set variety, fertilizer quantities and crop-stage targets for this field. Measure plot size, source flow and elevation. Have a drip supplier size the pumps against the actual head and lateral design. Install and test with water only; verify the rain, tank, probe, flow, pressure, dosing, power-failure and emergency-stop interlocks before loading an approved fertilizer recipe.
