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
from bs4 import BeautifulSoup
import requests
import re
from tqdm import tqdm

def parse_seatguru(airline_list: list) -> list:
    
    """
    Function to parse seatguru.com to retireve cabin class distributions for U.S. domestic airlines
    found there.  The other site to search is seatmaps.com and the function parse_seatmaps performs
    this parsing.

    Parameters:
    airline_list: a list of airlines' seatmap pages to parse on seatguru.com

    Returns:
    cabins_by_aircraft: a list of dictionaries containing cabin class data by airline and aircraft type
    
    """
    cabins_by_aircraft = []
    
    for airline in airline_list:
        
        response = requests.get("http://www.seatguru.com/airlines/"+airline+"/information.php")
        page_html = response.text
        #print(page_html)
        soup = BeautifulSoup(page_html, 'lxml')
        seatmaps = soup.find_all(class_="aircraft_seats")
        for seatmap in seatmaps:
            aircraft_record = {}
            equipment = seatmap.next_element.next_element.next_element
            aircraft_record["airline"] = airline
            aircraft_record["equipment"] = equipment
            seatcounts = seatmap.find_all(class_="seat_count")
            seattotal = 0
            busseats = 0
            for seatcount in seatcounts:
                numseats = seatcount.next_element
                seatclass = (numseats.next_element).strip()
                numseats = int(numseats)
                seattotal += numseats
                if seatclass in ["First", "Polaris", "Delta One","Business","Flagship Business","Flagship First","Business (Suite)","Big Front"]:
                    busseats += numseats
            seatfraction = round((busseats / seattotal),3)
            aircraft_record["seattotal"] = seattotal
            aircraft_record["seatfraction"] = seatfraction
            cabins_by_aircraft.append(aircraft_record)
    return cabins_by_aircraft

def parse_seatmaps(airline_list: list) -> list:

    """
        Function to parse seatmaps.com to retireve cabin class distributions for U.S. domestic airlines
        found there.  The other site to search is seatguru.com and the function parse_seatguru performs
        this parsing.

        Parameters:
        airline_list: a list of airlines' seatmap pages to parse on seatmaps.com

        Returns:
        cabins_by_aircraft: a list of dictionaries containing cabin class data by airline and aircraft type
        
        """
    cabins_by_aircraft = []
    
    for airline in tqdm(airline_list):
        # get main airline page
        res = requests.get('https://seatmaps.com/airlines/'+airline)
        page_html = res.text
        soup = BeautifulSoup(page_html, 'lxml')
        fleetlist = soup.find_all(class_="fleet-content-item")
        # pull list of equipment from main airline page
        for fleetitem in fleetlist:
            urls = fleetitem.find_all("a")
            #print(airline)
            for url in urls:
                # for each equipment, pull URL of subpage and ingest that
                aircraft_record = {}
                aircraft_record["airline"] = airline
                aircraft_record["equipment"] = url.contents[0]
                equiplink = url['href']
                res = requests.get('https://www.seatmaps.com'+equiplink)
                page_html = res.text
                soup = BeautifulSoup(page_html, 'lxml')
                seats_paragraph = soup.find('dd',class_='info-block__aircraft-overview').next_element.next_element
                #print(seats_paragraph)
                seats = seats_paragraph.split(':')
                cabins = seats[1].split(',')
                seattotal = seats[0].split("seats")
                #print(seattotal)
                seattotal = (seattotal[0][-4:])
                #print(seattotal)
                seattotal = int(seattotal)
                #print(seattotal)
                busseats = 0
                for cabin in cabins:
                    if 'First' in cabin:
                        busseats = int(cabin[:3].strip())
                seatfraction = round((busseats / seattotal),3)
                aircraft_record["seattotal"] = seattotal
                aircraft_record["seatfraction"] = seatfraction
                cabins_by_aircraft.append(aircraft_record)
    return cabins_by_aircraft

def cleanup_cabindata(cabindata: list) -> pd.DataFrame:
    """
    Function to clean up cabin class data by averaging different seatmaps for a single aircraft/airline pairing and reducing 
    aircraft designations to the IATA standard.

    Parameters:
    cabindata: a list of dictionaries containing the seatmap data

    Returns:
    clean_cabindata: a cleaned pandas dataframe of cabin class data by airline and aircraft type
    
    """

    airlinelist = ["American","United","Delta","Alaska","Frontier","Southwest","JetBlue"]
    for dictionary in tqdm(cabindata):
        if "american" in dictionary["airline"]:
            dictionary["airline"] = "AA"
        elif "united" in dictionary["airline"]:
            dictionary["airline"] = "UA"
        elif "delta" in dictionary["airline"]:
            dictionary["airline"] = "DL"
        elif "alaska" in dictionary["airline"]:
            dictionary["airline"] = "AS"
        elif "jetblue" in dictionary["airline"]:
            dictionary["airline"] = "B6"
        elif "frontier" in dictionary["airline"]:
            dictionary["airline"] = "F9"
        elif "allegiant" in dictionary["airline"]:
            dictionary["airline"] = "G4"
        elif "southwest" in dictionary["airline"]:
            dictionary["airline"] = "WN"
        elif "horizon" in dictionary["airline"]:
            dictionary["airline"] = "QX"
        elif "psa" in dictionary["airline"]:
            dictionary["airline"] = "OH"
        elif "endeavor" in dictionary["airline"]:
            dictionary["airline"] = "9E"
        elif "envoy" in dictionary["airline"]:
            dictionary["airline"] = "MQ"
        elif "skywest" in dictionary["airline"]:
            dictionary["airline"] = "OO"
        elif "spirit" in dictionary["airline"]:
            dictionary["airline"] = "NK"
        elif "republic" in dictionary["airline"]:
            dictionary["airline"] = "YX"
        elif "hawaiian" in dictionary["airline"]:
            dictionary["airline"] = "HA"

        # does the equipment have an ICAO designation in it e.g. (B738) in it?
        x = re.search(r'\(.+\)', dictionary["equipment"])
        if dictionary["equipment"]=="Airbus A320":
            dictionary["equipment"] = "A320"
        elif dictionary["equipment"]=="Airbus A320neo":
            dictionary["equipment"] = "A20N"
        elif "737-700" in dictionary["equipment"]:
            dictionary["equipment"] = "B737"
        elif "737-800" in dictionary["equipment"]:
            dictionary["equipment"] = "B738"
        elif "737-900" in dictionary["equipment"]:
            dictionary["equipment"] = "B739"
        elif "ERJ-175" in dictionary["equipment"]:
            dictionary["equipment"] = "E75S"
        elif "E75" in dictionary["equipment"]:
            dictionary["equipment"] = "E75S"
        elif "ERJ-140" in dictionary["equipment"]:
            dictionary["equipment"] = "E135"
        elif "A319" in dictionary["equipment"]:
            dictionary["equipment"] = "A319"
        elif dictionary["equipment"]=="Airbus A321":
            dictionary["equipment"] = "A321"
        elif dictionary["equipment"] == "Airbus A321neo":
            dictionary["equipment"] = "A21N"
        elif "E170" in dictionary["equipment"]:
            dictionary["equipment"] = "E170"
        elif "E175" in dictionary["equipment"]:
            dictionary["equipment"] = "E75S"
        elif "ERJ145" in dictionary["equipment"]:
            dictionary["equipment"] = "E145"
        elif "ERJ-145" in dictionary["equipment"]:
            dictionary["equipment"] = "E145"
        elif "CRJ-200" in dictionary["equipment"]:
            dictionary["equipment"] = "CRJ2"
        elif "CRJ-700" in dictionary["equipment"]:
            dictionary["equipment"] = "CRJ7"
        elif "CRJ-900" in dictionary["equipment"]:
            dictionary["equipment"] = "CRJ9"
        #elif "Q400" in dictionary["equipment"]:
        #    dictionary["equipment"] = "DH8D"
        elif "7M8" in dictionary["equipment"]:
            dictionary["equipment"] = "B38M"
        elif "(332)" in dictionary["equipment"]:
            dictionary["equipment"] = "A332"
        #elif "777" in dictionary["equipment"]:
        #    dictionary["equipment"] = "B772"
        elif "77W" in dictionary["equipment"]:
            dictionary["equipment"] = "B77W"
        elif "333" in dictionary["equipment"]:
            dictionary["equipment"] = "A333"
        elif "339" in dictionary["equipment"]:
            dictionary["equipment"] = "A339"
        elif "359" in dictionary["equipment"]:
            dictionary["equipment"] = "A359"
        elif "767-300ER" in dictionary["equipment"]:
            dictionary["equipment"] = "B763"
        elif "767-400ER" in dictionary["equipment"]:
            dictionary["equipment"] = "B764"
        elif "777-200ER" in dictionary["equipment"]:
            dictionary["equipment"] = "B772"
        elif "777-300ER" in dictionary["equipment"]:
            dictionary["equipment"] = "B77W"
        elif "A220-100" in dictionary["equipment"]:
            dictionary["equipment"] = "BCS1"
        elif "717" in dictionary["equipment"]:
            dictionary["equipment"] = "B712"
        elif "757-200" in dictionary["equipment"]:
            dictionary["equipment"] = "B752"
        elif "757-300" in dictionary["equipment"]:
            dictionary["equipment"] = "B753"
        elif "MD-88" in dictionary["equipment"]:
            dictionary["equipment"] = "MD88"
        elif "MD-90" in dictionary["equipment"]:
            dictionary["equipment"] = "MD90"
        elif "787-10" in dictionary["equipment"]:
            dictionary["equipment"] = "B78X"
        elif "787-8" in dictionary["equipment"]:
            dictionary["equipment"] = "B788"
        elif "787-9" in dictionary["equipment"]:
            dictionary["equipment"] = "B789"
        elif "A220-300" in dictionary["equipment"]:
            dictionary["equipment"] = "BCS3"
        elif "A330-200" in dictionary["equipment"]:
            dictionary["equipment"] = "A332"
        elif "E-170" in dictionary["equipment"]:
            dictionary["equipment"] = "E170"
        elif "MAX 8" in dictionary["equipment"]:
            dictionary["equipment"] = "B38M"
        elif "MAX 9" in dictionary["equipment"]:
            dictionary["equipment"] = "B39M"
        elif "CRJ-100/200" in dictionary["equipment"]:
            dictionary["equipment"] = "CRJ2"
        elif "7M9" in dictionary["equipment"]:
            dictionary["equipment"] = "B39M"
        elif "E70" in dictionary["equipment"]:
            dictionary["equipment"] = "E170"
        elif "CRJ-550" in dictionary["equipment"]:
            dictionary["equipment"] = "CRJ7"
        elif "ERJ-135" in dictionary["equipment"]:
            dictionary["equipment"] = "E135"
        elif "E-190" in dictionary["equipment"]:
            dictionary["equipment"] = "E190"
        elif "E190" in dictionary["equipment"]:
            dictionary["equipment"] = "E190"
        elif "A330-300" in dictionary["equipment"]:
            dictionary["equipment"] = "A333"
        elif "A330-900neo" in dictionary["equipment"]:
            dictionary["equipment"] = "A339"
        elif "A350-900" in dictionary["equipment"]:
            dictionary["equipment"] = "A359"

    tempdf = pd.DataFrame(cabindata)
    tempdf['Avg_seatfraction'] = tempdf.groupby(by=['airline','equipment'])['seatfraction'].transform('mean')
    tempdf["Avg_totalseats"] = tempdf.groupby(by=['airline','equipment'])['seattotal'].transform('mean')
    tempdf = tempdf.drop_duplicates(subset=["airline","equipment","Avg_totalseats","Avg_seatfraction"])
    tempdf = tempdf.drop(columns=["seattotal","seatfraction"])
    return tempdf


airline_list = ["as-alaska-airlines","aa-american-airlines","dl-delta","f9-frontier-airlines","ua-united",\
                "b6-jetblue-airways","g4-allegiant-air","wn-southwest-airlines","nk-spirit-airlines","ha-hawaiian-airlines",\
                "qx-horizon-air", "oh-psa-airlines","9e-endeavor-air","mq-envoy-air","oo-skywest","yx-republic-airways"]
print("Scraping:")
ret = parse_seatmaps(airline_list)
print("Cleaning:")
business_seatfractions = cleanup_cabindata(ret)
business_seatfractions.to_csv("cabinclasses.csv")