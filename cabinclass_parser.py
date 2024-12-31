import pandas as pd
from bs4 import BeautifulSoup
import requests
import re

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
        airline_list: a list of airlines' seatmap pages to parse on seatguru.com

        Returns:
        cabins_by_aircraft: a list of dictionaries containing cabin class data by airline and aircraft type
        
        """
    cabins_by_aircraft = []
    for airline in airline_list:
        # get main airline page
        res = requests.get('https://seatmaps.com/airlines/'+airline)
        page_html = res.text
        soup = BeautifulSoup(page_html, 'lxml')
        fleetlist = soup.find_all(class_="fleet-content-item")
        # pull list of equipment from main airline page
        for fleetitem in fleetlist:
            urls = fleetitem.find_all("a")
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
                seattotal = int(seattotal[0][-3:])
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
    for dictionary in cabindata:
        if "American" in dictionary["airline"]:
            dictionary["airline"] = "AA"
        elif "United" in dictionary["airline"]:
            dictionary["airline"] = "UA"
        elif "Delta" in dictionary["airline"]:
            dictionary["airline"] = "DL"
        elif "Alaska" in dictionary["airline"]:
            dictionary["airline"] = "AS"
        elif "JetBlue" in dictionary["airline"]:
            dictionary["airline"] = "B6"
        elif "Frontier" in dictionary["airline"]:
            dictionary["airline"] = "F9"
        elif "Allegiant" in dictionary["airline"]:
            dictionary["airline"] = "G4"
        elif "Southwest" in dictionary["airline"]:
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
        elif "Spirit" in dictionary["airline"]:
            dictionary["airline"] = "NK"
        elif "republic" in dictionary["airline"]:
            dictionary["airline"] = "YX"
        elif "Hawaiian" in dictionary["airline"]:
            dictionary["airline"] = "HA"

        # does the equipment have an ICAO designation in it e.g. (B738) in it?
        x = re.search(r'\(.+\)', dictionary["equipment"])
        if "A320" in dictionary["equipment"]:
            dictionary["equipment"] = "A320"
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
        elif "A321" in dictionary["equipment"]:
            dictionary["equipment"] = "A321"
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
        elif "Q400" in dictionary["equipment"]:
            dictionary["equipment"] = "DH8D"
        elif "7M8" in dictionary["equipment"]:
            dictionary["equipment"] = "B38M"
        elif "(332)" in dictionary["equipment"]:
            dictionary["equipment"] = "A332"
        elif "777" in dictionary["equipment"]:
            dictionary["equipment"] = "B772"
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
            dictionary["equipment"] = "B763"
        elif "777-200ER/LR" in dictionary["equipment"]:
            dictionary["equipment"] = "B77L"
        elif "777-300ER/LR" in dictionary["equipment"]:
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
        elif "Q200" in dictionary["equipment"]:
            dictionary["equipment"] = "DH8B"
        elif "Q300" in dictionary["equipment"]:
            dictionary["equipment"] = "DH8C"
        elif "EMB-120" in dictionary["equipment"]:
            dictionary["equipment"] = "E120"
        elif "SF3" in dictionary["equipment"]:
            dictionary["equipment"] = "SF34"
        elif "E-170" in dictionary["equipment"]:
            dictionary["equipment"] = "E170"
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
        elif "ATR-42" in dictionary["equipment"]:
            dictionary["equipment"] = "AT43"

    tempdf = pd.DataFrame(cabindata)
    tempdf['Avg_seatfraction'] = tempdf.groupby(by=['airline','equipment'])['seatfraction'].transform('mean')
    tempdf["Avg_totalseats"] = tempdf.groupby(by=['airline','equipment'])['seattotal'].transform('mean')
    tempdf = tempdf.drop_duplicates(subset=["airline","equipment","Avg_totalseats","Avg_seatfraction"])
    tempdf = tempdf.drop(columns=["seattotal","seatfraction"])
    return tempdf


airline_list = ["Alaska_Airlines","American_Airlines","Delta_Airlines","Frontier_Airlines","United_Airlines",\
                "JetBlue_Airways","Allegiant_Air","Southwest_Airlines","Spirit_Airlines","Hawaiian_Airlines"]
ret = parse_seatguru(airline_list)
cleaned = cleanup_cabindata(ret)
#print(cleaned)
airline_list = ["qx-horizon-air", "oh-psa-airlines","9e-endeavor-air","mq-envoy-air","oo-skywest","yx-republic-airways"]
ret = parse_seatmaps(airline_list)
cleaned2 = cleanup_cabindata(ret)
#print(cleaned2)
business_seatfractions = pd.concat([cleaned, cleaned2]).reset_index(drop=True)
#print ([type(c) for c in business_seatfractions.columns])
business_seatfractions.to_csv("cabinclasses.csv")