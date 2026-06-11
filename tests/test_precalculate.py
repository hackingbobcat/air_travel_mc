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

import precalculate
import pytest

def test_most_common_destinations_returns_dict():
    assert isinstance(precalculate.most_common_destinations("SEA","WA"), dict)

def test_most_common_destinations_bad_state():
    with pytest.raises(FileNotFoundError):
        precalculate.most_common_destinations("SEA","XY")

def test_most_common_destinations_bad_origin():
    with pytest.raises(ValueError, match="Origin airport not found!"):
        precalculate.most_common_destinations("XYZ","WA")

def test_airlines_by_route_bad_state():
    with pytest.raises(FileNotFoundError):
        precalculate.airlines_by_route("SMF","XY",["SEA"])

def test_airlines_by_route_bad_departure_airport():
    with pytest.raises(ValueError, match="Invalid departure airport"):
        precalculate.airlines_by_route("IAD","CA",["KSEA"])

def test_airlines_by_route_bad_arrival_airport_list():
    with pytest.raises(ValueError, match="Invalid arrival airport"):
        precalculate.airlines_by_route("OAK","CA",["KXYZ"])
