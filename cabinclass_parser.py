import pandas as pd
from bs4 import BeautifulSoup
import requests

def parse_seatguru(airline_list: list) -> list:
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
            seatfraction = busseats / seattotal
            aircraft_record["seatfraction"] = seatfraction
            cabins_by_aircraft.append(aircraft_record)
    return cabins_by_aircraft
airline_list = ["Alaska_Airlines","American_Airlines","Delta_Airlines","Frontier_Airlines","United_Airlines","JetBlue_Airways"]
ret = parse_seatguru(airline_list)
print(ret)