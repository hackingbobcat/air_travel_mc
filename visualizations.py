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
    a = -stats.poisson.logpmf(data, params[0]).sum()
    return a



def plot_emm_histogram(emissions: list) -> None:
    data = np.array(emissions)
    # remove zero data for skewed normal fit
    only_fliers = data[data != 0]
    #print(only_fliers)
    #result = minimize(negative_log_likelihood,  # function to minimize
    #              x0=np.ones(1),            # start value
    #              args=(only_fliers,),             # additional arguments for function
    #              method='Powell',          # minimization method, see docs
    #              )
    
    ae, loce, scalee = stats.exponnorm.fit(only_fliers)
    print(ae, loce, scalee)
    
    plt = sns.histplot(data=only_fliers, binwidth=100, binrange=(0,6000), stat="density")
    plt.set(xlabel='Emissions per traveler (kg)',
       ylabel='Probability density')
    xmin, xmax = plt.get_xlim()
    x = np.linspace(xmin, xmax, 100)
    fitdist = stats.exponnorm.pdf(x,ae, loce, scalee)
    #x_plot = np.arange(0, 6000,100)
    plt.plot(x, fitdist,color="black",
    linewidth=2,
    label='Fit result',
    )
    plt.show()
    #fig = plt.get_figure()
    #fig.savefig('histo.png')  
    return None

def viz_routes(emissions : list) -> None:
    airports = pd.read_csv("./flights/airports.dat", delimiter=',', names=['id', 'name', 'city', 'country', 'iata',
                                                                   'icao', 'lat', 'long', 'altitude', 'timezone',
                                                                   'dst', 'tz', 'type', 'source'])
    return None