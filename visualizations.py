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
#from scipy.optimize import minimize
from datetime import datetime

# All generated plots land in out/ (gitignored). Created on import so callers
# don't have to think about it.
OUT_DIR = Path(__file__).parent / "out"
OUT_DIR.mkdir(exist_ok=True)

colors = {
    'background': '#111111',
    'text': '#7FDBFF'
}

# From https://stackoverflow.com/questions/25828184/fitting-to-poisson-histogram
def negative_log_likelihood(params, data):
    a = -stats.poisson.logpmf(data, params[0]).sum()
    return a

def read_airport_latlon(filename: str) -> pd.DataFrame: 
    colnames = ["Index","Airport Name","City","Country","IATA Code", "ICAO Code","Latitude","Longitude","Altitude","Timezone","DST","TzTimezone","Type","Source"]
    allairports = pd.read_csv(filename, names=colnames)
    # filter the data set to US airports only
    us_airports = allairports.loc[(allairports["Country"] == "United States") | (allairports["Country"]=="Puerto Rico") \
                                  | (allairports["Country"]=="Virgin Islands") | (allairports["Country"]=="Guam") \
                                  | (allairports["Country"]=="American Samoa")]
    us_airports = us_airports[["IATA Code","Latitude","Longitude"]]
    us_airports = us_airports.astype({"Latitude":"float","Longitude":"float"})

    return us_airports

def plot_emm_histogram(emissions: list) -> None:
    data = np.array(emissions)
    only_fliers = data
    #print(only_fliers)
    #result = minimize(negative_log_likelihood,  # function to minimize
    #              x0=np.ones(1),            # start value
    #              args=(only_fliers,),             # additional arguments for function
    #              method='Powell',          # minimization method, see docs
    #              )
    
    ae, loce = stats.expon.fit(only_fliers)
    #print(ae, loce)
    testres = stats.kstest(only_fliers, 'expon', args=(ae, loce))
    #print(testres)
    sns.set_theme(style="white",rc={'figure.figsize':(11.7,8.27)})
    binwidth = 100
    binrange = (0, 6000)
    ax = sns.histplot(data=only_fliers, binwidth=binwidth, binrange=binrange, stat="probability", color="black")
    ax.set(xlabel='Emissions per traveler (kg)',
       ylabel='Probability')

    # Zoom inset over the heavy-flyer tail. Render the inset with the same bars
    # as the main plot (probability stat, 100-kg bins) so it's a true zoom, then
    # rescale the y-axis to the largest probability inside the visible window so
    # the small-probability bars are actually legible.
    tail_lo, tail_hi = 2000, 6000
    axins = ax.inset_axes([0.6, 0.4, 0.4, 0.3])
    sns.histplot(data=only_fliers, binwidth=binwidth, binrange=binrange, stat="probability", color="black", ax=axins)
    axins.set_xlim(tail_lo, tail_hi)
    bin_edges = np.arange(binrange[0], binrange[1] + binwidth, binwidth)
    counts, _ = np.histogram(only_fliers, bins=bin_edges)
    probs = counts / counts.sum() if counts.sum() else counts.astype(float)
    visible_mask = (bin_edges[:-1] >= tail_lo) & (bin_edges[:-1] < tail_hi)
    visible_max = probs[visible_mask].max(initial=0.0)
    axins.set_ylim(0, max(visible_max * 1.15, 1e-4))
    axins.set_xlabel('')
    axins.set_ylabel('')
    ax.indicate_inset_zoom(axins, edgecolor="black")
    plt.show()
    fig = ax.get_figure()
    fig.savefig(OUT_DIR / 'histo.png')
    return None

def plot_emm_by_origin(trips:pd.DataFrame) -> None:
    """
    Plots and saves plot of carbon dioxide emissions by origin airport following a Monte Carlo simulation.

    Parameters:
    trips: a pandas dataframe containing emissions data by trip, extracted from Traveler objects

    Returns: none
    
    """
    median_emm_by_origin = trips.groupby("origin").median().reset_index()
    median_emm_by_origin.rename(columns={'origin': 'origin', 'emissions': 'median_emissions'}, inplace=True)
    median_emm_by_origin = median_emm_by_origin.sort_values(by="median_emissions").reset_index(drop=True)
    # create 10 sets of median emissions groups
    median_emm_by_origin["median_group"] = (median_emm_by_origin.index.values//5)
    num_groups = median_emm_by_origin["median_group"].unique().tolist()
    palette = ['r','m','g','c','b']
    #print(median_emm_by_origin)
    combined_df = trips.merge(median_emm_by_origin, how='left',on='origin')
    #print(combined_df)
    # create ordered dataframe that is sorted alphabetically by origin
    origins_per_median_grp = combined_df.drop_duplicates(subset=["origin","median_group"]).sort_values(["median_group","origin"])
    origins_per_median_grp = origins_per_median_grp.drop(columns=["emissions", "median_emissions"]).reset_index(drop=True)
    origins_per_median_grp["origin_pos"] = (origins_per_median_grp.index.values % 5)
    print(origins_per_median_grp)
    df = combined_df.sort_values(['median_group','origin']).reset_index(drop=True)
    df = df.merge(origins_per_median_grp, how="left", on=["origin","median_group"])
    print(df.head(10))
    ax = sns.displot(data=df, x="emissions",hue="origin", col="median_group", palette=palette, col_wrap=5, 
                     log_scale=(False,False), legend=True, facet_kws={"legend_out":False},
                     kind="ecdf", height=3, aspect=0.7)
    ax.set_axis_labels("Round-trip Emissions (kg)", "Cumulative proportion")
    # unique series of origin airports
    ser_vals = pd.Series(df['origin'].unique())
    for axis in ax.axes.flatten():
        axis.set_title("")
        axis.set_xticks([500,1000,1500])
        axis.set_xticks([250,750,1250], minor=True)
        axis.set_xbound(lower=0,upper=1500)
    for axes, (i, d) in zip(ax.axes.ravel(), df.groupby(['median_group'])):
        # this is the overall legend for the figure, not displayed, but need attributes
        handles = ax.legend.legend_handles
        # labels for the overall legend
        labels = ax.legend.get_texts()
        # SUBSET MASTER SERIES OF serial
        vals = ser_vals[ser_vals.isin(d['origin'].unique())]
        idx = vals.index.tolist()
        if len(idx) > 0:
            axes.legend(handles = [handles[i] for i in idx], 
                   labels = vals.tolist(), loc="lower right")
    
    plt.show()
    ax.savefig(OUT_DIR / 'emissions_by_origin.png')

def plot_emm_by_airline(trips: pd.DataFrame) -> None:
    """
        Plots and saves plot of carbon dioxide emissions by airline following a Monte Carlo simulation.

        Parameters:
        trips: a pandas dataframe containing emissions data by trip, extracted from Traveler objects

        Returns: none
        
    """

    df = trips.sort_values(by="airline").reset_index(drop=True)
    ax = sns.displot(data=df, x="emissions", hue="airline",
                     log_scale=(False,False), legend=True, facet_kws={"legend_out":False},
                     kind="kde", multiple="stack", palette="gist_rainbow", cut=0)
    ax.set_axis_labels("Round-trip Emissions (kg)", "Probability density")
    ax.savefig(OUT_DIR / 'emissions_by_airline.png')
    plt.show()
    
    return None


def viz_routes(trips: pd.DataFrame) -> None:
    """
    viz_routes is a function to draw a plotly map of the routes represented in the trips selected by the Monte Carlo simulation.
    Some of this function is taken from:  https://www.kaggle.com/code/mbggbm/flight-routes-spatial-visualization-with-plotly.

    Parameters:
    trips: a pandas dataframe containing the origin airports and destination airports for all simulated trips
    

    Returns:
    None
    
    
    """
    # don't mutate the caller's DataFrame
    trips = trips.copy()

    # read airports data set and restrict to just the routes from the simulation
    airports = read_airport_latlon("./flights/airports.dat")
    airports = airports.loc[(airports["IATA Code"].isin(trips["origin"])) | (airports["IATA Code"].isin(trips["destination"]))]
    airports = airports.reset_index(drop=True)

    # make a column in the dataframe of all routes
    trips['ROUTE'] = tuple(zip(trips['origin'], trips['destination']))
    in_flights = trips.loc[trips["origin"].isin(airports["IATA Code"]),:].groupby(["destination"]).size().reset_index()
    out_flights = trips.loc[trips["origin"].isin(airports["IATA Code"]),:].groupby(["origin"]).size().reset_index()
    airports['COUNT'] = in_flights[0] + out_flights[0]
    airports = airports.fillna(0)
    print(airports)
    # remove duplicate routes
    trips = trips.drop_duplicates(subset='ROUTE')
    # Group routes. AB==BA
    trips.ROUTE = tuple(map(sorted, trips.ROUTE))
    trips.ROUTE = list(map(tuple, trips.ROUTE))
    trips.reset_index(drop=True)
    #print(trips)

    airportspy = [ dict(
        type = 'scattergeo',
        locationmode = 'USA-states',
        lon = airports['Longitude'],
        lat = airports['Latitude'],
        text = '<b>' + airports["IATA Code"].map(str) + '</b>',
        hoverinfo = 'text',
        marker = dict(
            size=np.array(airports.COUNT*20/max(airports.COUNT)),
            sizemin=2,
            color = "#000000",
            opacity = 1,
            line = dict(
                width=0,
                color='rgba(0, 0, 0, 0)'
            )          
        ))]


    flight_paths = []
    for i in range(len(trips)):
      
        aux_origin = airports.loc[airports['IATA Code']==list(zip(*trips.ROUTE))[0][i]]
        aux_destin = airports.loc[airports['IATA Code']==list(zip(*trips.ROUTE))[1][i]] 
        if aux_origin.empty:
            print(list(zip(*trips.ROUTE))[0][i])
        if aux_destin.empty:
            print(list(zip(*trips.ROUTE))[1][i])
        #print(aux_destin)
        flight_paths.append(
            dict(
                type = 'scattergeo',
                locationmode = 'USA-states',
                lon = [float(aux_origin.iloc[0]["Longitude"]), float(aux_destin.iloc[0]["Longitude"])],
                lat = [float(aux_origin.iloc[0]["Latitude"]), float(aux_destin.iloc[0]["Latitude"])],
                mode = 'lines',
                hoverinfo = 'skip',
                line = dict(
                    width = 0.5,
                    color="#000000"
                ),
            )
        )
    
    layout = go.Layout(
        showlegend = False, 
        geo = dict(
            scope='north america',
            projection=dict( type='orthographic' , scale = 1.4),
            showland = True,
            showocean = True,
            showcoastlines = True,
            showcountries = True,
            landcolor = 'rgb(255, 255, 255)',
            countrycolor = 'rgb(255, 255, 255)',
            coastlinecolor = 'rgb(90, 90, 90)',
            oceancolor = 'rgb(120, 120, 120)',
            bgcolor = 'rgb(255, 255, 255)',
            center = dict(lon=-100, lat=36)
        ),
        margin=go.layout.Margin(
         l=0,
         r=0,
         b=0,
         t=0,
         pad=0
        ),
        autosize=True,
        paper_bgcolor = 'rgb(255, 255, 255)',
        plot_bgcolor = 'rgb(255, 255, 255)'
                            )
    #print(flight_paths[0])
    fig = go.Figure(data=flight_paths+airportspy, layout=layout)
    fig.show()
    #fig.write_image(OUT_DIR / "routemap.png")
    return None

def plot_trips_per_traveler(number_of_trips: dict) -> None:
    """
    plots a histogram of the frequency of the number of trips per traveler used in the 
    Monte Carlo simulation.

    Parameters:
    number_of_trips: a dictionaryu containing the number of trips per traveler as the key and
    the frequency of this number of trips as the value

    Returns: none
    """
    trips_array =pd.DataFrame(list(number_of_trips.items()), columns=["Number of trips","Frequency"])
    trips_array = trips_array.apply(pd.to_numeric)
    print(trips_array.dtypes)
    ax = sns.barplot(trips_array, x="Number of trips",y = "Frequency",errorbar=None, gap=0)
    ax.set(xlabel='Number of trips per traveler',
       ylabel='Probability')
    ax.set_xticks([0,2,4,6,8,10,12,14,16,18,20,22,24,26,28,30])
    ax.set_xticks([1,3,5,7,9,11,13,15,17,19,21,23,25,27,29,31], minor=True)
    ax.set_yticks([0.05,0.15,0.25,0.35,0.45],minor=True)
    
    subset = trips_array.loc[trips_array["Number of trips"]>=20]
    print(subset)
    axins = ax.inset_axes([0.6,0.4,0.3,0.3],xlim=(20, 31), ylim=(0,0.003))
    axins.bar(trips_array["Number of trips"],trips_array["Frequency"])
    ax.indicate_inset_zoom(axins, edgecolor="black")
    plt.show()

    return None
