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
