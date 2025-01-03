from pathlib import Path
from numpy.polynomial import Polynomial
import json

def read_fuel_file(filename: Path) -> list:
    filehandler = Path(filename)
    with open(filehandler) as file:
        for line in file:
            yield line  # Yield each line one by one

lines = read_fuel_file("./flights/fuel_consumption_by_equipment.csv")
all_fuelburn = []
for i,line in enumerate(lines):
    if i ==0:
        fields = line.split(",")
        xs = [int(field) for field in fields if field != "Aircraft"]
    else:
        fuelfit = {}
        # Lose the newlines
        line = line.rsplit("\n")
        fields = line[0].split(",")
        # grab the aircraft type designator
        aircraft = fields[0]
        ys = [int(field) for field in fields[1:] if field !=""]
        fuelfit["aircraft"] = aircraft
        # different aircraft have different ranges, only use the ranges appropriate for each aircraft type
        xs_trimmed = xs[0:len(ys)]
        # fit a line to the fuel burn data from each row
        polyfit = Polynomial.fit(xs_trimmed, ys, 1)
        # make a nice list of the coefficients
        coefs = polyfit.convert().coef.tolist()
        fuelfit["coefs"] = coefs
        all_fuelburn.append(fuelfit)


with open("./flights/fuelburn.json", 'w') as fout:
    json.dump(all_fuelburn, fout)