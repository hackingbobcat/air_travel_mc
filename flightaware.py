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

import os
import requests
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("API_KEY")


def retrieve_equipment(depart:str, arrive:str) -> pd.DataFrame:

    """
    Function to retrieve all of the flights from the FlightAware AeroAPI between an defined origin airport and a defined
    destination airport during the period from 10 days before today's date to today's date.  Function costs $0.05 every
    time it is called!

    Parameters:
    depart: a string defining the 3-letter IATA code for the departure airport (must be US)
    arrive: a string defining the 3-letter IATA code for the arrival airport (must be US)

    Returns:
    a DataFrame containing the departure airport code, arrival airport code, airline code, and equipment for all flights
    between those airports over a 10-day period.

    Exceptions:
    ValueError: invalid IATA code passed for depart or arrive, or the API returned a non-200 status.
    requests.RequestException: the HTTP call itself failed (connection error, timeout, etc.).
    """


    AEROAPI_BASE_URL = "https://aeroapi.flightaware.com/aeroapi"
    AEROAPI = requests.Session()
    AEROAPI.headers.update({"Accept": "application/json; charset=UTF-8","x-apikey": API_KEY})
    if len(depart) != 3:
        raise ValueError(f"Invalid departure airport IATA code: {depart!r}")
    if len(arrive) != 3:
        raise ValueError(f"Invalid arrival airport IATA code: {arrive!r}")
    request_slug = AEROAPI_BASE_URL+"/airports/"+depart+"/flights/to/"+arrive
    payload = {'type': 'Airline', 'connection': 'nonstop','max_pages':1}
    res = AEROAPI.get(request_slug, params=payload, timeout=5)
    if res.status_code != 200:
        if res.status_code == 429:
            retry_after = res.headers.get("Retry-After", "unknown")
            print(f"Rate limited; retry after: {retry_after}")
        raise ValueError(f"AeroAPI returned status {res.status_code}")
    parseme = res.json()
    flight_list = []
    for flight in parseme["flights"]:
            flight_deets = {}
            flight_deets["operator"] = flight["segments"][0]["operator_iata"]
            flight_deets["equipment"] = flight["segments"][0]["aircraft_type"]
            flight_deets["distance"] = flight["segments"][0]["route_distance"]
            flight_list.append(flight_deets)

    df = pd.DataFrame(flight_list)
    df.to_pickle("./flights/"+depart+"_"+arrive+".pkl")
    return df


def calculate_equip_freq(flights:pd.DataFrame, airline:str) -> dict:
    """
    Calculates the frequencies of equipment being used to fly a specific route on a specific airline

    Parameters:
    flights: a pandas dataframe containing the equipment for all flights between two airports during a 10-day period along with their airlines
    airline: a two-character IATA code designating the airline for which equipment frequencies should be returned

    Returns:
    a dictionary containing the frequencies of all equipment used to operate flights between two airports for a specific airline
    """

    flights_by_airline = flights.loc[flights["operator"] == airline]
    counts = round(flights_by_airline["equipment"].value_counts(normalize=True),3).to_dict()
    return counts
