import matplotlib.pyplot as plt
import pandas as pd


#### Création des graphs #####
def create_rain_serie_grapfh(df_rain):
    fig = plt.figure(figsize=(5,3),)
    plt.bar(df_rain["time"], df_rain["intensity"],width=0.0833 ,edgecolor="black")
    plt.grid(axis="y", linewidth=.10, color="black")
    plt.xticks(range(int(min(df_rain["time"])), int(max(df_rain["time"])) + 1, 1))
    plt.xlabel("Temps (h)")
    plt.ylabel("Intensité (m/s)")
    plt.tight_layout()

    return fig

def create_hydrograph(df):
    return None