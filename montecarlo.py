# AirEmit — Monte Carlo simulation of per-passenger CO2 emissions from US domestic air travel.
# Copyright (C) 2026 Eric Lagally
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import pandas as pd
from random import choices
from tqdm import tqdm
import numpy as np
import json
import visualizations


number_of_trips = {0:0.52, 1:0.11, 2:0.1, 3:0.06, 4:0.05,5:0.02, 6:0.03, 7:0.01, 8:0.01, 9:0.007, 10:0.0063,11:0.0057,12:0.0051,13:0.0046, 14:0.0041, 15:0.0037,16:0.0033,
                   17: 0.003,18:0.0027,19:0.0024,20:0.0022,21:0.002, 22:0.0018,23:0.0016,24:0.0014,25:0.0013,26:0.0012,27: 0.0011,28:0.0009,29:0.0009,30:0.0008,31:0.0007}


# these are taken from the ICAO carbon emissions calculator methodology v 13, Appendix A.
passenger_load_factor = .791
passenger_to_cargo_factor = 0.9335
Yseat_factor = 1.5 # assuming 4 business/first class seats for every 6 economy class seats

class Traveler():
    def __init__(self, origin: str, destlist: list, airlines: list, traveler: int, num_trips: int, emissions: list):
        self.origin = origin
        self.num_trips = num_trips
        self.destlist = destlist
        self.traveler = traveler
        self.emissions = emissions
        self.airlines = airlines

    def return_emissions(self) -> list:
        return self.emissions

    def average_emissions(self) -> float:
        return np.mean(self.emissions)    
    
    def sum_emissions(self) -> float:
        return np.sum(self.emissions)
    
    def ret_origin(self) -> str:
        return self.origin
    
    def ret_airlines(self) -> list:
        return self.airlines

    def make_route_lists(self) -> tuple:
        # make tuples of origin and destination for each flight within a Traveler object
        org = []
        arr = []
        if len(self.destlist) > 0:
            for dest in self.destlist:
                org.append(self.origin)
                arr.append(dest)
        return (org, arr)


def sample_number_of_trips(number_flights_lookup: dict) -> int:

    """
    Function to return a number of trips for a given Monte Carlo iteration.  This provides the range for the loop
    that samples all other distributions.

    Parameters:
    number_flights_lookup: a dictionary containing numbers of flights per year and the frequency with which
    U.S. travelers take each number of flights.

    Returns:
    num_flights: a number of flights per year for a single Monte Carlo passenger
    """

    #make population and weights lists for number of flights
    population = list(number_flights_lookup.keys())
    weights = list(number_flights_lookup.values())

    # sample the number of trips distribution
    num_flights = choices(population=population, weights=weights)
    return num_flights[0]

def sample_departure_airport(departs: pd.DataFrame) -> str:
    
    """
    Function to sample from top 50 departure airports in the US.

    Parameters:
    departs: a dictionary of the top 50 most common departure airports for US domestic air travel along with their
    fequencies.  Uses IATA codes.

    Returns:
    airport:  a string containing the IATA code of the sampled departure airport.
    """
    # make population and weights lists of top 50 departure cities
    population = list(departs["IATA Code"])
    weights = list(departs["Frequency"])

    # sample the departure airport distribution 
    depart_airport = choices(population=population, weights=weights)
    return depart_airport[0].strip()

def pull_random_samples(departure_airport: str, alldest: pd.DataFrame, cabinclass: pd.DataFrame) -> dict:
    
    """
    Function to sample airline flight distributions, including the most common destination airports 
    from a provided departure airport, most common airlines for a given departure/destination
    pair, the most common equipment flown by a given airline on a given route, and distance of the given route.  

    Parameters:
    departure_airport: a string containing the IATA code for the departure airport.
    alldest: a pandas DataFrame containing rows for the most common destinations for top 50 most common US departure
    airports along with route distance, airline frequency on that route, and equipment frequency on that route by airline.
    

    Returns:
    samples:  a dictionary containing a sampled departure airport, a sampled destination airport, route distance for 
    the sampled route, a sampled airline for that route, and a sampled aircraft type for that airline on the 
    given route.
    """
    samples = {}
    
    samples["depart"] = departure_airport

    # create dataframe containing only most common destination airports for sampled departure airport
    destinations = alldest.loc[alldest["origin"]==departure_airport]

    # deduplicate the destinations dataframe
    destinations_dedup = destinations.drop_duplicates(subset=["destination"])
    
    # make population and weights lists of most frequent destination airports for the sampled departure airport
    population = destinations_dedup["destination"].to_list()
    weights = destinations_dedup["dest_freq"].to_list()

    # sample the destination airport distribution and add to dictionary
    arrive = choices(population=population, weights=weights)[0]
    #print(arrive)
    samples["destination"] = arrive
    
    # create dataframe containing only most common airlines for sampled route
    airlines = destinations.loc[destinations["destination"]==arrive]

    # deduplicate the airlines dataframe
    airlines_dedup = airlines.drop_duplicates(subset=["airline"])

    # make population and weights lists of most frequent airlines for the sampled route
    population = airlines_dedup["airline"].to_list()
    weights = airlines_dedup["airline_freq"].to_list()

     # sample the airline distribution and add to dictionary
    airline = choices(population=population, weights=weights)[0]
    samples["airline"] = airline

     # create dataframe containing only most common equipment for sampled airline and route
    equip = airlines.loc[airlines["airline"]==airline]

    # make population and weights lists of most frequent equipment for the sampled route and airline
    population = equip["equip"].to_list()
    weights = equip["equipfreq"].to_list()

    # sample the equipment distribution and add to dictionary
    aircraft = choices(population=population, weights=weights)[0]
    samples["equip"] = aircraft
    
    # look up route distance and add to dictionary
    samples["distance"] = int(equip.loc[equip["equip"] == aircraft, "distance"].iloc[0])

    # make weights for the cabins based on equipment
    
    bus_seats_filter = cabinclass[(cabinclass["airline"] == airline) & (cabinclass["equipment"] == aircraft)]
    bus_seats = bus_seats_filter["Avg_seatfraction"].iloc[0]
    weights = [bus_seats, 1-bus_seats]
    #print(weights)
    population = ["Business","Economy"]
    
    # sample the cabin distribution and add to dictionary
    cabin = choices(population=population, weights=weights)[0]
    samples["cabin"] = cabin

    return samples

def calculate_emissions(inputs: dict, emissions_lookup: dict, cabinclass: pd.DataFrame) -> float:

    """
    Function to calculate total flight emmissions for a given Monte Carlo passenger.

    Parameters:
    inputs: a dictionary containing the parameters for the emission calculation.
    emissions_lookup: a dictionary containing CO2-equivalent emissions per km traveled by aircraft type
    

    Returns:
    a float of the emissions in kg for the flight described in the inputs dictionary
    
    """
    # look up total fuel burn coefficients for aircraft type in question
    fuelburn_coefs = emissions_lookup[inputs["equip"]]
    # calculate total fuel burn based on trip distance
    fuelburn = fuelburn_coefs[0] + inputs["distance"]*fuelburn_coefs[1]
    total_seats_filter = cabinclass[(cabinclass["airline"] == inputs["airline"]) & (cabinclass["equipment"] == inputs["equip"])]
    total_seats = int(total_seats_filter["Avg_totalseats"].iloc[0])
    seat_fraction = float(total_seats_filter["Avg_seatfraction"].iloc[0])
    bus_seats = round(total_seats*seat_fraction,1)
    
    # calculate Yseat fraction for business and economy
    Yseat_bus = bus_seats*Yseat_factor
    Yseat_economy = (total_seats - bus_seats)
    occupied_Yseat_bus = Yseat_bus * passenger_load_factor
    occupied_Yseat_economy = Yseat_economy * passenger_load_factor
    total_occupied_Yseat = occupied_Yseat_bus + occupied_Yseat_economy

    if inputs["cabin"] == "Business":
        factor = 1.5
    else:
        factor = 1
    # this assumes all trips are round-trips.  If not, adjust first factor of 2
    # calculation taken from ICAO Carbon Emissions Methodology v13.1, August 2024
    emissions = round((2*(fuelburn * passenger_to_cargo_factor * factor) / total_occupied_Yseat) * 3.16,2)

    return emissions

def load_simulation_data(base_dir: str = ".") -> tuple:
    """Load and validate all data files needed by the simulation.

    Returns:
        (departure_airport_df, all_dest, cabinclass, emissions_coefs)
    """
    departure_airport_df = pd.read_csv(f"{base_dir}/flights/dest_freq.csv")
    all_dest = pd.read_csv(f"{base_dir}/flights/full_alldest.csv")
    cabinclass = pd.read_csv(f"{base_dir}/cabinclasses.csv")
    with open(f"{base_dir}/flights/fuelburn.json", 'r') as file:
        emissions_lookup = json.load(file)

    # Drop (airline, equip) rows from all_dest that have no matching cabin-class
    # entry; the sampler would otherwise crash on them in pull_random_samples /
    # calculate_emissions. Warn the user so they can extend cabinclasses.csv.
    cab_combos = cabinclass[["airline", "equipment"]].drop_duplicates().rename(
        columns={"equipment": "equip"}
    )
    before = len(all_dest)
    all_dest = all_dest.merge(cab_combos, on=["airline", "equip"], how="inner").reset_index(drop=True)
    dropped = before - len(all_dest)
    if dropped:
        raw_all_dest = pd.read_csv(f"{base_dir}/flights/full_alldest.csv")
        ad_combos = raw_all_dest[["airline", "equip"]].drop_duplicates()
        missing = ad_combos.merge(cab_combos, on=["airline", "equip"], how="left", indicator=True)
        missing = missing[missing["_merge"] == "left_only"][["airline", "equip"]]
        print(f"Warning: {dropped} sampling rows dropped because the following "
              f"{len(missing)} (airline, aircraft) combos have no entry in cabinclasses.csv:")
        for _, r in missing.iterrows():
            print(f"  {r['airline']:>3}  {r['equip']}")

    emissions_coefs = {d['aircraft']: d['coefs'] for d in emissions_lookup}
    return departure_airport_df, all_dest, cabinclass, emissions_coefs


def get_route_distance(origin: str, destination: str, all_dest_df: pd.DataFrame) -> int:
    """Return the route distance in km for an origin-destination pair."""
    mask = (
        (all_dest_df["origin"] == origin.upper().strip()) &
        (all_dest_df["destination"] == destination.upper().strip())
    )
    rows = all_dest_df.loc[mask]
    if rows.empty:
        raise ValueError(f"Route {origin}-{destination} not found in dataset")
    return int(rows.iloc[0]["distance"])


def get_typical_aircraft(
    origin: str, destination: str, airline: str, all_dest_df: pd.DataFrame
) -> str:
    """Return the most-flown aircraft for (origin, destination, airline) by equipfreq."""
    mask = (
        (all_dest_df["origin"] == origin.upper().strip()) &
        (all_dest_df["destination"] == destination.upper().strip()) &
        (all_dest_df["airline"] == airline.upper().strip())
    )
    rows = all_dest_df.loc[mask]
    if rows.empty:
        raise ValueError(
            f"No route data for {origin}-{destination} operated by {airline}"
        )
    return rows.loc[rows["equipfreq"].idxmax(), "equip"]


def monte_carlo_loop(
    iterations: int,
    departure_airport_df: pd.DataFrame,
    all_dest: pd.DataFrame,
    cabinclass: pd.DataFrame,
    emissions_coefs: dict,
) -> list:

    all_travelers = []

    # define zero trip data for populating Traveler object when no trips selected
    zero_origin = "N/A"
    zero_emissions = [0]
    for traveler_idx in tqdm(range(iterations)):
        # define number of trips
        trips = sample_number_of_trips(number_of_trips)
        if trips == 0:
            traveler = Traveler(zero_origin, [], [], traveler_idx, 0, zero_emissions)
        else:
            # all trips by a single traveler depart from the same origin airport
            dept = sample_departure_airport(departure_airport_df)
            emissions = []
            destlist = []
            airline_list = []
            for _ in range(trips):
                # for each trip for this traveler, sample all the distributions
                samples = pull_random_samples(dept,all_dest,cabinclass)
                destlist.append(samples["destination"])
                airline_list.append(samples["airline"])
                # and calculate the total emissions for all trips for this traveler
                emissions.append(calculate_emissions(samples, emissions_coefs, cabinclass))
            traveler = Traveler(samples["depart"], destlist, airline_list, traveler_idx, trips, emissions)
            #print(f"This traveler's total emissions were {traveler.sum_emissions()} kg")
            #print(f"Average emissions for this passenger's trips were {traveler.average_emissions()} kg")
        all_travelers.append(traveler)
    print(f"Simulation complete with {iterations} iterations") 


    return all_travelers

def calculate_emission_statistics(emissions: list) -> dict:
    """
    Calculate summary statistics for a distribution of CO2 emissions.

    Parameters:
    emissions: a list of per-traveler total CO2 emissions in kg, as returned by
    the Monte Carlo simulation.

    Returns:
    a dictionary with keys 'mean', 'median', and 'std', each holding the
    corresponding statistic in kg.
    """
    return {
        "mean": np.mean(emissions),
        "median": np.median(emissions),
        "std": np.std(emissions),
    }

if __name__ == "__main__":
    # run the Monte Carlo loop and generate results
    _data = load_simulation_data()
    results = monte_carlo_loop(1000, *_data)
    emit = []
    origins = []
    flight_org = []
    flight_dest = []
    flight_emm = []
    flight_airline = []
    for result in results:
        # calculate total emissions for each traveler
        origins.append(result.ret_origin())
        emit.append(result.sum_emissions())
        (org,arr) = result.make_route_lists()
        emissions_for_flight = result.return_emissions()
        airlines_for_flight = result.ret_airlines()
        for i, apt in enumerate(org):
            flight_org.append(apt)
            flight_dest.append(arr[i])
            flight_emm.append(emissions_for_flight[i])
            flight_airline.append(airlines_for_flight[i])
    stats = calculate_emission_statistics(emit)
    print(stats)
    flightroutes = pd.DataFrame(data={'origin':flight_org, 'destination':flight_dest})
    origin_emm = pd.DataFrame(data={'origin': flight_org, 'emissions': flight_emm})
    airline_emm = pd.DataFrame(data={'airline':flight_airline, 'emissions':flight_emm})
    # find rows in origin_emm with zero emissions - these are Travelers with no trips
    index_names = origin_emm[ origin_emm['emissions'] == 0 ].index
    # drop the identified rows
    origin_emm.drop(index_names, inplace = True)
    #origin_emm.to_csv("originemm.csv")
    #visualizations.plot_emm_by_origin(origin_emm)
    #visualizations.plot_emm_by_airline(airline_emm)
    #visualizations.plot_emm_histogram(emit)
    visualizations.viz_routes(flightroutes)
    #visualizations.plot_trips_per_traveler(number_of_trips)