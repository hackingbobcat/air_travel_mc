import pandas as pd
import os

def most_common_destinations(departure:str, state:str) -> dict:
    """
    A function to calcualte the most common destination airports from a given departure airport.  Uses Bureau of Transportation
    Statistics on-time flight data:  https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr

    Parameters:
    departure: a three-letter string indicating the IATA code of the departure airport
    state: a two-letter state code indicating which US state the departure airport is located within

    Returns: a dictionary comtaining the top 25 destination airports from the given departure airport along with their normalized frequencies.
    Frequenices add to 100%.

    Exceptions:

    """
    filename = "./flights/"+state+".csv"
    df = pd.read_csv(filename)
    df2 = df.loc[df["ORIGIN"]==departure]
    # Top 40 destinations usually capture ~80% of total flights
    freqs = df2["DEST"].value_counts().nlargest(40)
    # Convert to percentages
    percent = freqs / freqs.sum()
    # convert to dictionary
    LUT = percent.to_dict()
    return LUT

def airlines_by_route(departure:str, state:str, arrivals:list) -> pd.DataFrame:
    """
    Function to return the percentage with which different airlines fly a given route.  

    Parameters:
    departure:  three-letter string representing the IATA code for origin airport
    state: a two-letter state code indicating which US state the departure airport is located within
    arrivals:  list containing the IATA codes for the most commmon destination airports from the given origin airport

    Returns:
    pandas DataFrame containing the percentage of each airline flying the given route
    """
    filename = "./flights/"+state+".csv"
    df = pd.read_csv(filename)
    freqs = []
    for arrival in arrivals:

        airlines = df[(df["ORIGIN"]==departure) & (df["DEST"]==arrival)]
        freq = airlines["OP_UNIQUE_CARRIER"].value_counts(normalize=True).to_list()
        #freq["origin"] = departure
        #freq["destination"] = arrival
        freqs.append(freq)
    airlines_routes = pd.DataFrame(freqs)
    print(airlines_routes)
    return airlines_routes

airlines_by_route("LGA","NY",["ORD","ATL","BOS"])