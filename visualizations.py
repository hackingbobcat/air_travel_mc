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
    print(ae, loce)
    testres = stats.kstest(only_fliers, 'expon', args=(ae, loce))
    print(testres)
    ax = sns.histplot(data=only_fliers, binwidth=100, binrange=(0,6000), stat="density",kde=True)
    ax.set(xlabel='Emissions per traveler (kg)',
       ylabel='Probability density')
    #xmin, xmax = ax.get_xlim()
    #x = np.linspace(xmin, xmax, 100)
    #fitdist = stats.expon.pdf(x, ae, loce)
    #x_plot = np.arange(0, 6000,100)
    #ax.plot(x, fitdist,color="black",
    #linewidth=2,
    #label='Fit result',
    #)
    plt.show()
    fig = ax.get_figure()
    fig.savefig('histo.png')  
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
                lat = [float(aux_origin.iloc[0]["Latitude"]), float(aux_destin.iloc[0]["Latitude"]) ],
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
    fig.write_image("routemap.png")
    return None

