import os
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import pandas as pd
from dotenv import load_dotenv
import datetime
import time
import json

load_dotenv()
API_KEY = os.getenv("API_KEY")

# Getting start and end dates
#enddate = datetime.datetime.now().isoformat()
#initdate = enddate - datetime.timedelta(days=10)
#initdate = initdate.isoformat()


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
    ConnectionError: AeroAPI Connection Error occurred
    TimeoutError: AeroAPI request timed out.
    """


    AEROAPI_BASE_URL = "https://aeroapi.flightaware.com/aeroapi"
    AEROAPI = requests.Session()
    AEROAPI.headers.update({"Accept": "application/json; charset=UTF-8","x-apikey": API_KEY})  
    assert len(depart) == 3, "Invalid departure airport IATA code"
    assert len(arrive) == 3, "Invalid arrival airport IATA code"
    request_slug = AEROAPI_BASE_URL+"/airports/"+depart+"/flights/to/"+arrive
    payload = {'type': 'Airline', 'connection': 'nonstop','max_pages':1}
    try:
        res = AEROAPI.get(request_slug, params=payload, timeout=5)
        if res.status_code != 200:
            if res.status_code == 429:
                 print("Reply after: "+res.headers["Reply-After"])
            raise ValueError(res.status_code)
    except ConnectionError:
        print("AeroAPI connection error!")
    except TimeoutError:
        print("AeroAPI request timed out")
    parseme = res.json()
    #print(parseme)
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
