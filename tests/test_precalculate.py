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
