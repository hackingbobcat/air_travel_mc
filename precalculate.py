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
import os
from pathlib import Path
from csv import DictReader
from flightaware import retrieve_equipment, calculate_equip_freq
from tqdm import tqdm
import time

def most_common_destinations(departure:str, state:str) -> dict:
    """
    A function to calculate the most common destination airports from a given departure airport.  Uses Bureau of Transportation
    Statistics on-time flight data:  https://www.transtats.bts.gov/DL_SelectFields.aspx?gnoyr_VQ=FGJ&QO_fu146_anzr=b0-gvzr

    Parameters:
    departure: a three-letter string indicating the IATA code of the departure airport
    state: a two-letter state code indicating which US state the departure airport is located within

    Returns: a dictionary containing the top 25 destination airports from the given departure airport and their normalized 
    frequencies. Frequencies add to 100%.

    Exceptions:

    """
    filename = "./flights/"+state+".csv"
    try:
        df = pd.read_csv(filename)
    except pd.errors.ParserError:
        raise RuntimeError("Parser error")
    df2 = df.loc[df["ORIGIN"]==departure]
    if df2.empty:
        raise ValueError("Origin airport not found!")
    # Top 40 destinations usually capture ~80% of total flights
    freqs = df2["DEST"].value_counts().nlargest(40)
    # Convert to percentages
    percent = freqs / freqs.sum()
    # convert to dictionary
    LUT = percent.to_dict()
    return LUT

def airlines_by_route(departure:str, state:str, arrivals:list) -> list:
    """
    Function to return the percentage with which different airlines fly a given route.  

    Parameters:
    departure:  three-letter string representing the IATA code for origin airport
    state: a two-letter state code indicating which US state the departure airport is located within
    arrivals:  list containing the IATA codes for the most common destination airports from the given origin airport

    Returns:
    list of dicts (one per arrival) of the normalized frequency of each airline flying that route.  Frequencies add to 100%.

    Exceptions:
    FileNotFoundError: no routes file exists for the given state.
    ValueError: departure or arrival airport is not present in the routes file for that state.
    """
    filename = "./flights/"+state+".csv"
    df = pd.read_csv(filename)
    freqs = []
    if df[df["ORIGIN"]==departure].empty:
        raise ValueError(f"Invalid departure airport {departure!r} for state {state!r}.")
    for arrival in arrivals:
        if df[df["DEST"]==arrival].empty:
            raise ValueError(f"Invalid arrival airport {arrival!r} for departure {departure!r}.")
        airlines = df[(df["ORIGIN"]==departure) & (df["DEST"]==arrival)]
        freq = round(airlines["OP_UNIQUE_CARRIER"].value_counts(normalize=True),3).to_dict()
        freqs.append(freq)

    return freqs

def build_alldest_df():
    """
  
    Function to build the "all destinations" dataframe from which the Monte Carlo loop will sample.  

    Parameters:


    Returns:
    pandas DataFrame containing the all destination airports by departure airport, along with the frequencies of each destination,
    the frequencies of each airline flying to each destination, the frequencies of each equipment type for each of these rows, and 
    the route distance.  
    """

    
    alldest_list = []
    alldest_row = {}
    with open("./flights/dest_freq.csv", 'r') as f:
        dict_reader = DictReader(f)
        list_of_airports = list(dict_reader)
    #print(list_of_airports)
    #list_of_airports = [{"IATA Code":"SEA", "State":"WA"}]
    for origin in tqdm(list_of_airports):
        print("Departure airport is: "+origin["IATA Code"].strip())
        # get most common destinations and their frequencies
        destinations = most_common_destinations(origin["IATA Code"].strip(),origin["State"].strip())
        arrivals = list(destinations.keys())
        arrival_freqs = list(destinations.values())
        # get most common airlines by route and their frequencies
        airlines = airlines_by_route(origin["IATA Code"].strip(),origin["State"].strip(),arrivals)
        for (i, arrival) in enumerate(arrivals):
            #check for existing data first to reduce cost
            data = Path("./flights/"+origin["IATA Code"].strip()+"_"+arrival+".pkl")
            if data.exists():
                df = pd.read_pickle(data)
                print("Data exists, reading pickle file")
            else:
                print("Fetching data from AeroAPI in 10 seconds...")
                time.sleep(10)
                # the line of code below costs $0.05 every time it is called, per page!
                df = retrieve_equipment(origin["IATA Code"].strip(),arrival)
            # Below line for testing
            #df = pd.read_pickle("my_data.pkl")
            #print(df)
            print(arrival)
            #print(airlines[i])
            # iterate through this arrival airport's airlines
            if len(df) != 0:  # check to see if in fact there are no longer any nonstops between these airports
                for key, value in airlines[i].items():
                    # for each airline, calculate its frequency to that arrival airport
                    equipfreq = calculate_equip_freq(df, key)
                    #print(equipfreq)
                    # iterate through each type of equipment for the given airline
                    for e, fre in equipfreq.items():
                        # generate an alldest row and append to list
                        alldest_row["origin"] = origin["IATA Code"].strip()
                        alldest_row["destination"] = arrival
                        alldest_row["dest_freq"] = arrival_freqs[i]
                        alldest_row["airline"] = key
                        alldest_row["airline_freq"] = value
                        alldest_row["equip"] = e
                        alldest_row["equipfreq"] = fre
                        alldest_row["distance"] = int(df.iloc[0]["distance"])
                        #print(alldest_row)
                        alldest_list.append(alldest_row)
                        alldest_row = {}
            else:
                print(f"Found origin and destination with no flights: {origin["IATA Code"].strip()} to {arrival}")
                continue
    alldest_df = pd.DataFrame(alldest_list)
    print(alldest_df)
    return alldest_df

#outdf = build_alldest_df()
#outdf.to_csv('./flights/full_alldest.csv')