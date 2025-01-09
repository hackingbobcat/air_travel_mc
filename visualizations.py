import matplotlib.pyplot as plt
import seaborn as sns
import plotly.offline as py
import plotly.graph_objs as go

import pandas as pd
import numpy as np

import matplotlib.colors as mc
import matplotlib.cm as cmx

import geopandas as gpd
from shapely.geometry import LineString

from scipy import stats
from scipy.optimize import minimize

colors = {
    'background': '#111111',
    'text': '#7FDBFF'
}

# From https://stackoverflow.com/questions/25828184/fitting-to-poisson-histogram
def negative_log_likelihood(params, data):
    return -stats.poisson.logpmf(data, params[0]).sum()



def plot_emm_histogram(emissions: list) -> None:
    result = minimize(negative_log_likelihood,  # function to minimize
                  x0=np.ones(1),            # start value
                  args=(emissions,),             # additional arguments for function
                  method='Powell',          # minimization method, see docs
                  )
    
    plt = sns.histplot(data=emissions, binwidth=100, binrange=(10,6000))
    plt.set(xlabel='Emissions per traveler (kg)',
       ylabel='Number of travelers')
    x_plot = np.arange(10, 6000,100)
    plt.plot(x_plot, stats.poisson.pmf(x_plot, result.x),
    marker='o', linestyle='',
    label='Fit result',
)
    fig = plt.get_figure()
    fig.savefig('histo.png')  
    return None

def viz_routes(emissions : list) -> None:
    airports = pd.read_csv("./flights/airports.dat", delimiter=',', names=['id', 'name', 'city', 'country', 'iata',
                                                                   'icao', 'lat', 'long', 'altitude', 'timezone',
                                                                   'dst', 'tz', 'type', 'source'])
    return None