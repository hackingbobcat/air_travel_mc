import pandas as pd
import os
import glob
import json

def check_all_origins():
    fileslist = glob.glob("./flights/*.pkl")
    for i, file in enumerate(fileslist):
        df = pd.read_pickle(file)
        if len(df) == 0:
            print("Zero-length file found!")
            print(fileslist[i])
    return None

def check_individual_flight(filename: str) -> None:
    file = pd.read_pickle(filename)
    print(file)
    return None

check_individual_flight("./flights/DFW_IAH.pkl")
