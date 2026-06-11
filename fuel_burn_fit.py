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