# AirEmit

A Monte Carlo simulation of per-passenger CO₂ emissions from US domestic air travel.

The simulation builds up an empirical population of US travelers — each with a sampled annual flying habit, origin airport, set of destinations, airlines, aircraft types, and cabin classes — and computes per-passenger emissions for every trip using the ICAO Carbon Emissions Methodology v13.1 (August 2024).

## What the simulation does

For each Monte Carlo iteration (one synthetic US traveler over one year):

1. **Number of trips** is drawn from an empirical US distribution — about 52% of travelers take zero domestic flights in a year, ~11% take one, ~10% take two, and the long tail extends to 31 trips/year.
2. **Origin airport** is drawn from the top ~50 US departure airports, weighted by share of domestic departures.
3. For each trip, four conditional draws are chained from a precomputed (origin, destination, airline, equipment) frequency table:
   - destination given origin
   - airline given the route
   - aircraft type given airline and route
   - cabin (Business or Economy) given airline and aircraft
4. **Emissions** for each trip are computed in kg CO₂ via the ICAO formula, using:
   - Fuel-burn coefficients fit linearly per aircraft type from ICAO fuel consumption tables
   - ICAO passenger load factor (0.791) and passenger-to-cargo factor (0.9335)
   - Y-seat factor of 1.5 for business/first-class seats
   - Cabin multiplier of 1.5× for Business, 1.0× for Economy
   - Round-trip assumption (2× factor)

Each iteration produces a `Traveler` object with its origin, destinations, airlines, and per-trip emissions. The default run is 1000 iterations.

## Installation

```bash
pip install -r requirements.txt
```

The `flights/` directory is gitignored (it holds BTS state CSVs, per-route AeroAPI pickles, and the master sampling table — far too large to track via git). A clean clone will not include it; you need to obtain or rebuild the data before the simulation can run. Specifically, the loop needs:

- `flights/dest_freq.csv` — top-50 US departure airports (hand-curated)
- `flights/full_alldest.csv` — master (origin, destination, airline, equipment) sampling table
- `flights/fuelburn.json` — per-aircraft fuel-burn fits

To rebuild from scratch:

1. Download BTS on-time flight data per state from [transtats.bts.gov](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ) into `flights/<STATE>.csv`.
2. Put a FlightAware AeroAPI key in `.env` as `API_KEY=...`.
3. Uncomment the `outdf = build_alldest_df()` lines at the bottom of `precalculate.py` and run it. **Each AeroAPI call costs $0.05**; the script caches results in `flights/<ORIG>_<DEST>.pkl` so reruns are free.
4. Run `python fuel_burn_fit.py` to regenerate `flights/fuelburn.json` from `flights/fuel_consumption_by_equipment.csv` (the latter is derived from `ICAO_fuel_consumption_by_aircraft_type.xlsx`).

## Running

```bash
python montecarlo.py
```

The run prints mean and standard deviation of per-traveler annual emissions, and writes plots into `out/` (gitignored). Edit the `monte_carlo_loop(1000)` call near the bottom of `montecarlo.py` to change the iteration count.

To run the tests:

```bash
pytest tests
```

## Results

The figures below summarize a representative 1000-iteration run. To regenerate them, run `python montecarlo.py` — output PNGs land in `out/`.

### Distribution of trips per traveler

![Trips per traveler](docs/figures/trips_per_traveler_distribution.png)

The empirical distribution that drives the simulation. Roughly half of US adults take no domestic flights in a typical year, the next ~11% take exactly one, and the right tail decays slowly to 31 trips/year. The inset zooms the 20–31 range to make the long tail legible.

### Per-traveler emissions

![Per-traveler emissions histogram](docs/figures/histo.png)

Distribution of total annual emissions (kg CO₂) per simulated traveler. The bulk of mass sits well under 1000 kg, dominated by zero-trip travelers and single short-haul round trips. The inset zooms 2000–6000 kg to show the heavy-flyer tail. The distribution is approximately exponential — fit parameters are computed in `plot_emm_histogram` for reference.

### Emissions by origin airport

![Emissions by origin](docs/figures/emissions_by_origin.png)

Empirical CDFs of round-trip emissions per origin airport. Origins are sorted by median emissions and bucketed into groups of five for legibility — each facet shows five airports whose typical trips fall in a similar emissions range. Airports cluster by typical route distance: short-haul-dominant hubs (regional Northeast / Southeast) land in the lower-median facets, while West Coast and longer-haul gateway hubs land in the higher-median facets.

### Emissions by airline

![Emissions by airline](docs/figures/emissions_by_airline.png)

Stacked kernel density of round-trip emissions per airline. Differences between carriers reflect their network shape (regional carriers concentrate on short-haul; legacy carriers carry more long-haul mass) and their fleet mix (newer narrow-bodies have lower per-passenger fuel burn than older equipment).

### Route map

When the `viz_routes` call is uncommented at the bottom of `montecarlo.py`, a Plotly map of every sampled route opens interactively, with airports sized by activity. Uncomment the `fig.write_image(...)` line in `visualizations.py:viz_routes` to also save it as `out/routemap.png`. It's a sanity check that the sampling is producing a realistic-looking US domestic network.

## Data pipeline

The Monte Carlo loop is fast because all the expensive work happens beforehand. The simulation's inputs:

- **`flights/<STATE>.csv`** — Bureau of Transportation Statistics on-time flight data, one CSV per US state. Source of origin/destination/carrier records.
- **`flights/dest_freq.csv`** — Top ~50 US departure airports with state and overall frequency.
- **`flights/<ORIG>_<DEST>.pkl`** — Cached FlightAware AeroAPI responses (~10 days of flights per route). The pickle cache exists because each API call costs $0.05.
- **`flights/full_alldest.csv`** — Master sampling table, built by `precalculate.build_alldest_df()`: one row per (origin, destination, airline, equipment) tuple with its frequencies and distance. This is what the Monte Carlo loop samples from.
- **`flights/fuelburn.json`** — Linear fuel-burn fits per aircraft type, produced by `fuel_burn_fit.py` from `flights/fuel_consumption_by_equipment.csv`.
- **`cabinclasses.csv`** — Business-vs-economy seat fractions per airline+aircraft, scraped by `cabinclass_parser.py` from seatmaps.com / seatguru.com.
- **`flights/airports.dat`** — OpenFlights airport database (IATA, lat/lon) for the route map.

The `flights/` directory is gitignored in its entirety (size); a fresh clone will need it rebuilt — see the Installation section above. State CSVs come from [transtats.bts.gov](https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ).

## Project layout

```
.
├── montecarlo.py           Main simulation loop
├── precalculate.py         Builds full_alldest.csv from BTS + AeroAPI inputs
├── flightaware.py          FlightAware AeroAPI client (cached)
├── cabinclass_parser.py    Scrapes seatmaps.com / seatguru.com
├── fuel_burn_fit.py        Linear fuel-burn fits per aircraft type
├── visualizations.py       Plot functions (writes to out/)
├── webapplication.py       Taipy web UI for entering a custom itinerary
├── sensitivity.py          Sensitivity-analysis stubs (work in progress)
├── check_flights.py        Integrity checks on the per-route pickle cache
├── tests/                  pytest suite
├── scratch/                Standalone seaborn/scipy snippets (not part of the simulation)
└── docs/figures/           Figures shown in this README
```

## Limitations and notes

- **Round-trip assumption.** Every sampled trip is treated as round-trip; one-way travel would scale the per-trip emissions by 0.5. Change the `2 *` factor in `calculate_emissions` to model one-ways.
- **US domestic only.** The state-level BTS data covers domestic carriers and routes; international travel is out of scope.
- **Temporal snapshot.** The AeroAPI cache is a 10-day snapshot per route; the BTS data is for a single reporting period. The model represents the network as of when the inputs were collected, not a long-run average.
- **Cabin class is binary.** First / Premium-Economy / Polaris / Delta One are all rolled up into "Business" in the cabin-fraction table.

## References

The simulation methodology and aircraft fuel-burn coefficients are drawn from ICAO's published carbon emissions calculator documentation (Methodology v13.1, August 2024).

## License

Copyright (C) 2026 Eric Lagally.

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.

The full license text is in the [LICENSE](LICENSE) file.
