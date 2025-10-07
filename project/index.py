import pandas as pd
import numpy as np
from dash import html, dcc
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import dash

from project.app import app
from components._map import map
from components._histogram import hist
from components._controllers import *


# ================================================================
# Data ingestion and transform
# ================================================================
df_data = pd.read_csv("./database/cleaned_data.csv", index_col=0)
# Calculo de latitude e longitude
mean_lat = df_data['LATITUDE'].mean()
mean_long = df_data['LONGITUDE'].mean()
# Calculo de metragem
df_data['size_m2'] = df_data['GROSS SQUARE FEET'] / 10.764
# Tratando colunas de ano que não são informado
df_data = df_data[df_data['YEAR BUILT'] > 0]
# Convertendo o SALES DATE para datetime
df_data['SALE DATE'] = pd.to_datetime(df_data['SALE DATE'])
# Correção de algumas colunas de metragem desproporcional
# Essa correção de dados serve para a nossa visualização dos dados no grafico

df_data.loc[df_data["size_m2"] > 10000, "size_m2"] = 10000
df_data.loc[df_data["SALE PRICE"] > 50000000, "SALE PRICE"] = 50000000
df_data.loc[df_data["SALE PRICE"] < 100000, "SALE PRICE"] = 1000000




# ================================================================
# Layout
# ================================================================

app.layout = dbc.Container(
    children=[
        dbc.Row([
            dbc.Col([controlers], md=3),
            dbc.Col([map, hist], md=9)
        ])
        
    ], fluid=True,
)


# ================================================================
# Callbacks Histogram
# ================================================================
@app.callback(
    Output("hist-graph", "figure"),
    Input("location-dropdown", "value"),
    Input("slider-square-size", "value"),
    Input("dropdown-color", "value")
)

def update_hist(location, square_size, color_map):
    if location is None:
        df_intermediate = df_data.copy()
    else:
        df_intermediate = df_data[df_data["BOROUGH"] == location] if location !=0 else df_data.copy()
      
        size_limit = slider_size[int(square_size)] if square_size is not None else df_data["GROSS SQUARE FEET"].max()
        df_intermediate = df_intermediate[df_intermediate["GROSS SQUARE FEET"] <= size_limit]
        
    hist_fig = px.histogram(df_intermediate, x=color_map, opacity=0.75)
    hist_layout = go.Layout(
        margin=go.layout.Margin(l=10, r=0, t=0, b=50),
        showlegend=False,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    hist_fig.layout = hist_layout
    return hist_fig

# ================================================================
# Callbacks Mapa
# ================================================================
@app.callback(
    Output("map-graph", "figure"),
    Input("location-dropdown", "value"),
    Input("slider-square-size", "value"),
    Input("dropdown-color", "value")
)


def update_map(location, square_size, color_map):
    if location is None:
        df_intermediate = df_data.copy()
    else:
        df_intermediate = df_data[df_data["BOROUGH"] == location] if location !=0 else df_data.copy()
      
        size_limit = slider_size[int(square_size)] if square_size is not None else df_data["GROSS SQUARE FEET"].max()
        df_intermediate = df_intermediate[df_intermediate["GROSS SQUARE FEET"] <= size_limit]

    
    px.set_mapbox_access_token(open("./keys/mapbox_key").read())
    
    colors_rgb = px.colors.sequential.GnBu
    df_quantiles = df_data[color_map].quantile(np.linspace(0, 1, len(colors_rgb))).to_frame()
    df_quantiles = (df_quantiles - df_quantiles.min()) / (df_quantiles.max() - df_quantiles.min())
    df_quantiles["colors"] = colors_rgb
    
    df_quantiles.set_index(color_map, inplace=True)
    
    color_scale = [[i, j] for i, j in df_quantiles["colors"].items()]
    
    
    
    map_fig = px.scatter_mapbox(df_intermediate, lat="LATITUDE", lon="LONGITUDE", color=color_map,
                                size="size_m2", size_max=15, zoom=10, opacity=0.4)
    
    map_fig.update_layout(mapbox=dict(center=go.layout.mapbox.Center(lat=mean_lat, lon=mean_long)),
                          template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)",
                          margin=go.layout.Margin(l=10, r=10, t=10, b=10))

    map_fig.update_coloraxes(colorscale=color_scale)
    
    return map_fig

if __name__ == '__main__':
    app.run(debug=True)