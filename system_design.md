# Sandava onion automation pilot

## 1. Design brief and limits

This is a production-oriented **0.10-acre pilot design** for a small onion plot in Sandava/Athwad, Ahilyanagar taluka, Maharashtra. It assumes no pump, tank, drip set, controller or sensors are already present. It assumes a usable water source and power connection already reach the plot edge. A new borewell, dug well, farm pond, long source pipeline, land purchase, fencing, solar array or transformer is not costed because those depend on a site survey and can exceed the automation budget.

The system automates routine measurements, two-zone drip irrigation, recipe-based A/B fertilizer injection, water and solution checks, logs and alerts. It does not remove nursery work, transplanting, weeding, crop scouting, maintenance or harvest. A person still checks the field and resolves faults.

This is a pilot design, not a turnkey commissioned installation. Before buying pumps or laying pipe, a local drip dealer/irrigation engineer must measure elevation, source-water delivery, suction lift, pipe lengths, row geometry, available electricity and actual flow. A soil and irrigation-water report is required before setting thresholds or fertilizer recipes.

## 2. Plot basis

- Area: 0.10 acre = about 404.7 m² = 0.0405 ha.
- Sizing sketch only: approximately 20 m x 20 m. Replace with a tape-measured plot drawing.
- Split into two similar 0.05-acre management zones. Separate normally-closed valves let one shared booster pump water one zone at a time.
- A starting layout allowance is 800 m of 16 mm drip lateral with nominal 1.0-1.2 L/h emitters around 30 cm apart. Confirm that the crop-row spacing, bed arrangement and lateral discharge fit the selected pump curve. This quantity is not a final pipe design.
- Use broad beds/raised beds and positive drainage for the Kharif cycle. Do not let a weather station's rain reading substitute for checking standing water and blocked drains.

## 3. Crop calendar and variety choice

The four-month window means roughly 100-120 days **after transplanting (DAT)**. Nursery time comes earlier. ICAR-DOGR/NHRDF guidance commonly uses about 45-55 day seedlings depending on season; exact age and variety are locally confirmed.

| Cycle | Practical planning window for Maharashtra | Crop profile | Automation emphasis |
|---|---|---|---|
| Kharif | Raise nursery in the second half of June; plan transplanting around the first half of August, subject to local nursery and monsoon conditions | Season-suitable short-day Kharif seed, for example a current locally recommended Bhima type | Drainage and rain lockouts first; frequent rainfall and high humidity trigger alerts and more scouting, not automatic sprays |
| Rabi | Raise nursery in autumn; plan transplanting in December-January, adjusted to local extension guidance | Rabi seed suited to Maharashtra/Nashik-Rahuri-Pune production zone, such as a currently available recommended DOGR/MPKV variety | Moisture-controlled irrigation through dry months; no routine irrigation near maturity and stop timing follows crop/extension guidance |

Some varieties mature in 100-120 DAT; the exact date depends on season, cultivar and field conditions. Do not promise a yield from the automation hardware. Buy certified seed from a traceable dealer, confirm the variety's season label, and follow the current MPKV Rahuri/KVK Pravara recommendation for this village.

## 4. What to measure and how it changes an action

| Signal / parameter | Sensor or method | Automation use | Limits |
|---|---|---|---|
| Root-zone water content | Four rugged calibrated moisture probes, two per zone, at representative onion root depth | A zone can request a bounded pulse only when the valid probes agree that it is dry; recheck after soak | Calibrate in the actual soil. The simulator's moisture index is illustrative. Do not copy its threshold as volumetric water content. |
| Air temperature and relative humidity | Shielded outdoor T/RH sensor | Heat/humidity alerts, trend log, increase scouting priority | These readings alone do not diagnose plant stress or disease. |
| Rain | Tipping-bucket gauge plus rain-wet input | Lock out irrigation during rain; log rainfall | Rain at the gauge can differ from rain on the crop. Soil probes still verify root-zone status after rain. |
| Wind and solar/light | Compact weather station | Weather trend and advisory/evaporation estimate; flag extreme conditions | Never make a pesticide-spray decision from this station alone. |
| Soil temperature | Two waterproof probes | Trend at root depth, diagnose unexpected root-zone changes | It is logged and used as context; no unsupported automatic treatment. |
| Soil pH, salinity/EC, organic carbon, available NPK, S and micronutrients | Accredited/recognized soil laboratory before the crop; repeat when advised | Determines fertilizer and amendment prescription | Low-cost “NPK” sticks are not accepted as a calibrated fertility plan. Soil pH is not inferred from irrigation-water pH. |
| Source water pH, EC, alkalinity/sodium/chloride as appropriate | Irrigation-water lab panel; calibrated handheld pH/EC checks | Select filter, fertilizer compatibility and flush/maintenance action | Water pH/EC does not identify a specific nutrient deficiency. Never auto-inject acid from this pilot. |
| Fertigation solution EC | Inline EC monitor after mixing, plus periodic handheld cross-check | Block fertilizer dose when solution EC is out of the commissioned range; alert and flush only under the written recipe | EC measures total ionic conductivity, not N, P, K separately. Recipe and total nutrient amount come from the lab-based crop plan. |
| Water flow and line pressure | Pulse flow meter + pressure sensor/switch | Prove water is moving; detect no-flow, leak/burst, blocked filter or off-pressure event | Commission meter factor against a known container/volume. |
| Tank level and stock-tank level | Float/level switches | Prevent dry running and prevent injection when stock is empty | A level sensor does not validate fertilizer identity or concentration. Label stock tanks. |
| Crop health, weeds, thrips and disease | Human scouting; optional fixed camera for photographs | Create a scouting alert and dated photo record | Image recognition is advisory only. A person confirms symptoms and follows registered label/extension advice. |

## 5. System architecture

```mermaid
flowchart LR
  SRC[Existing source at plot edge] --> XFER[Transfer pump]
  XFER --> TANK[Covered 2,000 L buffer tank<br/>low + high float switches]
  TANK --> BOOST[1 HP booster pump<br/>overload + dry-run protection]
  BOOST --> FILT[120-mesh disc filter<br/>gauge + pressure switch]
  FILT --> FLOW[Flow meter]
  FLOW --> MIX[Injection point + check valve<br/>static mixer + bypass]
  MIX --> ZM[Two-zone manifold]
  ZM --> V1[Normally-closed valve A]
  ZM --> V2[Normally-closed valve B]
  V1 --> DA[Zone A onion beds + 2 probes]
  V2 --> DB[Zone B onion beds + 2 probes]
  SA[Weather station: air T/RH, rain, wind, solar] --> PLC[Local controller + watchdog]
  SOIL[Moisture + soil temperature] --> PLC
  CHEM[Solution EC + tank levels] --> PLC
  FLOW --> PLC
  PLC --> PUMP[Pump contactor + interlocks]
  PLC --> VALVE[Zone valves + A/B dosing pumps]
  PLC --> LOG[Local log/dashboard + optional alerts]
```

### Water path and hydraulic notes

1. The transfer pump fills the covered buffer tank from the existing source and stops at the high-level float. Low level generates a refill alert.
2. The booster pump draws from the tank, passes water through a filter/regulator and flow/pressure sensing, then feeds the zone manifold.
3. For each event the controller opens one zone valve, confirms pressure, starts the booster, checks flow, meters a volume cap, stops the booster and closes the valve.
4. Dripline end flushes and filter cleaning points must be accessible. Select screen/disc/media filtration after seeing source-water solids. The flow meter must be downstream of the filter and upstream of the zone split.
5. A local installer sizes pumps using actual total dynamic head and measured discharge. Nameplate horsepower alone is not a sizing method.

## 6. Control and fertigation policy

### Irrigation state machine

`IDLE -> VALIDATE SENSORS -> CHECK LOCKOUTS -> OPEN ONE VALVE -> VERIFY PRESSURE/FLOW -> METER SHORT PULSE -> STOP PUMP -> CLOSE VALVE -> SOAK -> RECHECK`

Hard stops: rain lockout; tank below minimum; bad/stale/disagreeing probes; low/high pressure; no flow; excess flow; overlong run; daily water budget exhausted; controller watchdog; emergency stop. Any hard stop closes the normally-closed valve and de-energizes the pump contactor. A fault remains latched until inspection.

Stage targets are not universal percentages. Field commissioning establishes a calibrated moisture threshold from the soil texture, plant stage and local irrigation advice. Start with conservative short pulses, observe after the soil soak period, and tune based on measured soil response. Forecasts and solar/wind estimates can reduce unnecessary runs, but local moisture and hardwired lockouts stay authoritative when Internet service fails.

### Fertilizer injection

- Lab report and crop-stage plan specify total nutrients and allowed injection days. The controller stores an operator-approved recipe in grams of each fertilizer and dilution-water volume for this 404.7 m² block.
- Stock A and stock B stay separate. Do not concentrate calcium nitrate with phosphate or sulfate fertilizers in the same stock tank. Check actual fertilizer compatibility and product labels.
- Dose only during an active, confirmed irrigation event. Interlock the two dosing pumps to flow, valve, tank level, solution EC and daily recipe limits. Meter each pump by calibrated volume or mass; do not dose by uncalibrated timer alone.
- Inject in a controlled middle portion of the irrigation event, then flush with clean water. Log recipe ID, actual dose, litres, EC and alarms.
- EC is a safety/trend check, not a substitute for nutrient mass balance. High EC blocks dose; do not auto-correct by adding water-soluble fertilizer or acid blindly. Periodically compare inline EC/pH instruments with calibrated handheld meters.
- Keep manual bypass valves, clearly labelled stock tanks, secondary containment and backflow prevention. Do not inject pesticides in this fertigation circuit.

## 7. Crop stage automation and human work

| Stage | Controller work | Human work that remains |
|---|---|---|
| Nursery and site prep | Log weather, test sensors/flows, prepare alert limits; irrigation can run on nursery zone only if separately plumbed | Seed selection, nursery hygiene, hardening, bed formation, manure incorporation, transplanting |
| 0-20 DAT establishment | Frequent small moisture checks, short pulses, low daily cap; fertilizer only if in the approved schedule | Confirm establishment, replace missing plants, weed and visually inspect |
| 21-45 DAT leaf growth | Calibrated irrigation; scheduled recipe doses within approved nutrient plan | Scout thrips/weeds, check leaf colour and unevenness, clean filter |
| 46-85 DAT bulb enlargement | Tight water tracking, prevent major swings; split doses only within recipe plan | Check bulb formation, drainage and symptoms; no last-minute unverified nutrient additions |
| 86-105 DAT maturation | Reduce/stop nutrient injection as plan specifies; watch maturity and disease signals | Decide harvest maturity; verify local variety and season response |
| Near harvest | No fertigation; irrigation cutoff/taper is a crop-specific rule | Harvest, cure, grade and store. Never let an automation timer decide harvest readiness alone. |

Minimum practical human routine: respond to alerts, walk the plot at least daily during critical establishment and rainy periods, inspect crop/lines, and flush/clean the filter on its pressure-drop or maintenance schedule. A camera cannot replace plant diagnosis.

## 8. Electrical and chemical safety

- Controller GPIO never drives a pump, mains motor or solenoid directly. Use rated contactors/isolated outputs, overload protection, RCCB, MCB, surge protection, earthing, outdoor cable glands and a physical emergency stop.
- Put mains equipment in a correctly rated lockable enclosure; a qualified electrician handles mains wiring. Verify fail-closed behavior with the water source off before applying fertilizer.
- Use normally-closed water valves. Provide manual isolation, pressure relief and a manual bypass. Never run a pump dry or against a closed line.
- Keep chemical stock tanks labelled and locked away from children/livestock. Use gloves/eye protection and the manufacturer label. Provide bunding/secondary containment and backflow prevention.
- Do not add automatic acid dosing or chemical spraying to this build. Water correction and pesticides need a separate written, locally approved procedure.

## 9. Configuration and start-up sequence

1. Measure the plot, elevation, source flow, static/dynamic head, source-water quality and electrical supply. Obtain local written quote and pump curve.
2. Soil and water tests: pH, EC method, organic carbon, NPK, sulphur/micronutrients, texture/infiltration and water pH/EC/alkalinity/sodium/chloride.
3. Ask MPKV Rahuri/KVK Pravara or an authorized local agronomist to set the crop/variety, season, transplant date and fertilizer recipe from those tests.
4. Install tank, transfer and booster pumps, filter, meter, bypass, valves, flush lines and the controller. Mark zone boundaries and sensor locations.
5. Calibrate each moisture probe in the plot soil; check representative wet/dry points and compare probes. Set conservative threshold, soak delay and per-event/daily litre caps.
6. Calibrate flow meter and each fertilizer pump by measured water/mass. Verify stock-tank empty, high EC, rain, sensor fault, no-flow, high-flow, low-pressure, power loss and emergency-stop scenarios without crop chemicals.
7. Run a supervised water-only pilot. Verify valve sequence, pressure uniformity and soil response. Only then load the signed-off season recipe and start supervised fertigation.
8. Review daily log and alarms weekly. Change only one threshold at a time and record the change. Keep a manual watering/fertilizer log as a fallback.

## 10. Cost basis

See [cost_estimate_0.10acre.csv](cost_estimate_0.10acre.csv) for the full line-by-line allowance. Current planning totals:

- Installed one-time system allowance: **₹1,79,500**.
- Rabi crop cycle allowance: **₹19,800**.
- Kharif crop cycle allowance: **₹24,300**.
- First-year capex plus one Rabi and one Kharif crop: **₹2,23,600**.
- Planning uncertainty: at least ±15% before local quotes, and potentially much more if source water, lift/head, power or construction differ.

The two seasonal input budgets are not automatic nutrient prescriptions. They include a provisional soil-test-directed fertilizer allowance and labour. Land rent, new well/borewell, water source construction, long pipeline, solar power, insurance, harvest transport, pesticide sprays, financing and subsidy are excluded. Prices vary by brand, freight, tax, dealer and season. The budget intentionally does not subtract an unapproved subsidy.

Because controller, weather station and safety systems are fixed costs, this full automation is expensive on only 0.10 acre. If the farmer cannot share the controller and water system with additional crop area, a lower-cost version can remove auto fertigation and use calibrated manual dosing. That would no longer meet the requested full-auto fertilizer target.

## 11. References used

- [Ahilyanagar district profile](https://ahilyanagar.maharashtra.gov.in/en/about-district/district-profile/) and [district rainfall records](https://ahilyanagar.maharashtra.gov.in/en/about-district/rainfall/): regional hot/dry and uneven-rainfall context.
- [ICAR Rabi advisory for onion](https://www.icar.gov.in/sites/default/files/2022-09/Rabi-Agro-Advisory-2021-22_0.pdf#page=162): soil, spacing, nutrient and sulfur guidance; local soil-test recommendation takes precedence.
- [ICAR-DOGR onion variety and season information](https://dogr.res.in/index.php/component/content/article/onion-agropedia-2?layout=edit) and [DOGR varieties](https://www.dogr.res.in/index.php/research/varieties-developed?layout=edit): season, maturity, soil pH/EC and variety information.
- [NHRDF onion production guidance](https://nhrdf.com/Onion.html): Maharashtra seedling/transplanting windows and spacing context.
- [MahaDBT PMKSY-PDMC scheme](https://www.mahadbt.maharashtra.gov.in/Farmer/SchemeData/SchemeData?str=E9DDFA703C38E51AC7B56240D6D84F28): current portal eligibility, pre-sanction and subsidy process. Approval and eligible unit cost are not assumed in this budget.
- [IndiaMART inline drip price listing](https://www.indiamart.com/proddetail/16-mm-drip-irrigation-inline-lateral-pipe-300-meter-2852205498073.html), [Sintex official 2,000 L tank page](https://www.sintexonline.com/water-tanks/sintex-classic-double-wall-dw/?attribute_pa_capacity=2000-ltr&attribute_pa_colour=white), [Venturi listing example](https://www.orchardsolutions.in/store/venturi-injector-assembly-fertilizer-injection-system), [1-inch NC valve example](https://www.tsktech.in/product/1-inch-inlet-outlet-diaphragm-solenoid-valve/): indicative retail anchors, not a complete local quotation.
- [Government fertilizer MRP reference](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2353160&lang=1&reg=3): fertilizer prices are regulated/subsidized and may change; final crop input allowance is deliberately a rounded local-purchase budget.
