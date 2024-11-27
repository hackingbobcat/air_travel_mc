import os
import requests
import pandas as pd
from dotenv import load_dotenv
import datetime
import time

load_dotenv()
API_KEY = os.getenv("API_KEY")

# Getting start and end dates
enddate = datetime.datetime.now().isoformat()
initdate = enddate - datetime.timedelta(days=10)
initdate = initdate.isoformat()


def retrieve_equipment(depart:str, arrive:str) -> pd.DataFrame:

    """
    Function to retrieve all of the flights from the FlightAware AeroAPI between an defined origin airport and a defined 
    destination airport during the period from 10 days before today's date to today's date.  

    Parameters:
    depart: a string defining the ICAO code for the departure airport (must be US)
    arrive: a string defining the ICAO code for the arrival airport (must be US)

    Returns:
    a DataFrame containing the departure airport code, arrival airport code, airline code, and equipment for all flights
    between those airports over a 10-day period.

    Exceptions:
    ConnectionError: AeroAPI Connection Error occurred
    TimeoutError: AeroAPI request timed out.
    """

    assert len(depart) == 4, "Invalid departure airport ICAO code"
    assert len(arrive) == 4, "Invalid arrival airport ICAO code"
    request_slug = "https://aeroapi.flightaware.com/aeroapi/airports/"+depart+"/flights/to/"+arrive
    payload = {'type': 'Airline', 'connection': 'nonstop', 'start': initdate, 'end': enddate,'maxpages':'10'}
    headers = {'Accept': 'application/json; charset=UTF-8', 'x-apikey': API_KEY}
    try:
        res = requests.get(request_slug, params=payload, headers=headers)
    except ConnectionError:
        print("AeroAPI connection error!")
    except TimeoutError:
        print("AeroAPI request timed out")
    parseme = res.json()
    df = pd.DataFrame(parseme)
    return df

def calculate_equip_freq(flights:pd.DataFrame, airline:str) -> dict:
    """
    Calculates the frequencies of equipment being used to fly a specific route on a specific airline
    
    Parameters:
    flights: a pandas dataframe containing the equipment for all flights between two airports during a 10-day period along with their airlines
    airline: a three-leter code designating the airline for which equipment frequencies should be returned
    
    Returns:
    a dictionary containing the frequencies of all equipment used to operate afligths between two airports for a specific airline
    """
    return None

