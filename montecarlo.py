import pandas as pd
from random import choices
from precalculate import most_common_destinations, airlines_by_route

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
    return num_flights

def sample_departure_airport(departs: dict) -> str:
    
    """
    Function to sample from top 50 departure airports in the US.

    Parameters:
    departs: a dictionary of the top 50 most common departure airports for US domestic air travel along with their
    fequencies.  Uses IATA codes.

    Returns:
    airport:  a string containing the IATA code of the sampled departure airport.
    """
    # make population and weights lists of top 50 departure cities
    population = list(departs.keys())
    weights = list(departs.values())

    # sample the departure airport distribution and add to dictionary
    depart_airport = choices(population=population, weights=weights)
    

def pull_random_samples(departure_airport: str, alldest: pd.DataFrame) -> dict:
    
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
    destinations = alldest.loc[alldest["depart"]==departure_airport]

    # deduplicate the destinations dataframe
    destinations_dedup = destinations.drop_duplicates(subset=["arrive"])
    
    # make population and weights lists of most frequent destination airports for the sampled departure airport
    population = destinations_dedup["arrive"].to_list()
    weights = destinations_dedup["dest_freq"].to_list()

    # sample the destination airport distribution and add to dictionary
    arrive = choices(population=population, weights=weights)
    samples["destination"] = arrive
    
    # create dataframe containing only most common airlines for sampled route
    airlines = destinations.loc[destinations["arrive"]==arrive]

    # deduplicate the airlines dataframe
    airlines_dedup = airlines.drop_duplicates(subset=["airline"])

    # make population and weights lists of most frequent airlines for the sampled route
    population = airlines_dedup["airline"].to_list()
    weights = airlines_dedup["airline_freq"].to_list()

     # sample the airline distribution and add to dictionary
    airline = choices(population=population, weights=weights)
    samples["airline"] = airline

     # create dataframe containing only most common equipment for sampled airline and route
    equip = airlines.loc[airlines["airline"]==airline]

    # make population and weights lists of most frequent equipment for the sampled route and airline
    population = equip["equip"].to_list()
    weights = equip["equip_freq"].to_list()

    # sample the equipment distribution and add to dictionary
    aircraft = choices(population=population, weights=weights)
    samples["equip"] = aircraft
    
    # look up route distance and add to dictionary
    samples["distance"] = int(equip.loc[equip["equip"] == aircraft, "distance"].iloc[0])

    return samples

def calculate_emissions(inputs: dict, emissions_lookup: dict) -> float:

    """
    Function to calculate total flight emmissions for a given Monte Carlo passenger.

    Parameters:
    inputs: a dictionary containing the parameters for the emission calculation.
    emissions_lookup: a dictionary containing CO2-equivalent emissions per km traveled by aircraft type
    

    Returns:
    
    """


    return None

def monte_carlo_loop(iterations: int) -> float:

    for i in range(iterations):
        pull_random_samples()

    return None