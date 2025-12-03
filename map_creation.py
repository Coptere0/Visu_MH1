################################################
# POUR UTILISATION STREAMLIT !!!!!!!!!!!!!!!!! #
################################################
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.ticker import FuncFormatter
import numpy as np
from io import StringIO
import networkx as nx
from adjustText import adjust_text
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import re

#### Création de  la carte d'occupation des sols ####
def read_asc_file(map_file, with_title=True):
    lines = map_file.splitlines()  # Diviser en lignes
    if with_title:
        metadata_lines = lines[1:7]
        # Extraire les lignes de données (à partir de la 8ème ligne)
        data_lines = '\n'.join(lines[7:])
    else:
        metadata_lines = lines[0:6]
        # Extraire les lignes de données (à partir de la 7ème ligne)
        data_lines = '\n'.join(lines[6:])
    # Utiliser StringIO pour simuler un fichier
    data_io = StringIO(data_lines)
    # Lire les données avec genfromtxt
    data = np.genfromtxt(data_io, filling_values=-9999)  # Gère les valeurs manquantes
    data = data.astype(float)
    # data = data.astype(int)  # Conversion en entiers
    data = np.where(data==-9999,np.nan, data) 
    # Extraire les métadonnées
    metadata = {}
    for line in metadata_lines:
        key, value = line.split()
        metadata[key] = float(value) if '.' in value else int(value)

    return metadata, data


####  Création de la carte d'occupation des sols ####
#  map_file = fichier asc décodé de la carte d'occupation des sols
#  dictio = dictionnaire des paramètres d'occupation des sols
#  palette = palette de couleur dans l'ordre d'apparition des types de sols : 
#            Forest -> House -> Road -> Water Surface -> Grass -> Gully -> Impervious Surface 
def create_soil_map(map_file, dictio, palette=['#3a7535', '#f0f000', '#000000', '#0008ff', '#2eff2e', '#eb4034', '#7a807a',]):
    # Récupération des métadata
    metadata, data = read_asc_file(map_file)
    cmap = ListedColormap(palette)
    bounds = [x-0.5 for x in dictio.keys()] + [max(dictio.keys())+0.5]# bornes pour les valeurs
    norm = BoundaryNorm(bounds, cmap.N)
    # Afficher la carte
    fig = plt.figure(figsize=(10,6),dpi=500)
    plt.imshow(data, cmap=cmap,  aspect="equal", norm=norm,interpolation=None, extent=[
        metadata['xllcorner'],
        metadata['xllcorner'] + metadata['ncols'] * metadata['cellsize'],
        metadata['yllcorner'],
        metadata['yllcorner'] + metadata['nrows'] * metadata['cellsize'],
    ])
    plt.xlabel('Longitude')
    plt.ylabel('Latitude')
    plt.grid(False)

    # Légende personnalisée
    patches = [mpatches.Patch(color=palette[i-1], label=dictio[i]['name']) for i in dictio]
    plt.legend(handles=patches,bbox_to_anchor=(-0.2, -0.25, 1.3, .102), loc='lower left',
                      ncols=3, mode="expand", borderaxespad=0.)
                      

    return fig

def create_mask_map(map_file, alpha=1):
    # Récupération des métadata
    metadata, data = read_asc_file(map_file)
    fig = plt.figure(figsize=(10,6),dpi=500)
    plt.imshow(data,interpolation=None,alpha=alpha, aspect="equal",cmap="Pastel2_r", extent=[
        metadata['xllcorner'],
        metadata['xllcorner'] + metadata['ncols'] * metadata['cellsize'],
        metadata['yllcorner'],
        metadata['yllcorner'] + metadata['nrows'] * metadata['cellsize'],
    ])
    plt.xlabel('Longitude')
    plt.ylabel('Latitude')
    
    return fig



#### Création de la carte d'élévation ####
def create_elevation_map(map_file, ):
    # Récupération des métadata
    metadata, data = read_asc_file(map_file)
    # Afficher la carte
    fig = plt.figure(figsize=(10,6),dpi=500)
    plt.imshow(data, interpolation=None, aspect="equal", extent=[
        metadata['xllcorner'],
        metadata['xllcorner'] + metadata['ncols'] * metadata['cellsize'],
        metadata['yllcorner'],
        metadata['yllcorner'] + metadata['nrows'] * metadata['cellsize'],
    ])
    plt.xlabel('Longitude')
    plt.ylabel('Latitude')
    plt.colorbar( orientation="horizontal", location="bottom", fraction=.025, aspect=30, format=FuncFormatter(lambda v, _: f"{int(v)} m" ))
    
    return fig


#### Création de la carte du réseau d'assainissement ####
def create_res_map(df_conduits, df_nodes,mask_map=None, show_node_id=False):
    fig = create_mask_map(mask_map)
    # Créer un graphe avec networkx
    G = nx.Graph()
    # Ajouter les nœuds avec leurs coordonnées
    for _, row in df_nodes.iterrows():
        G.add_node(row['Node'], pos=(row['X'], row['Y']))
    # Ajouter les arêtes (conduits)
    for _, conduit in df_conduits.iterrows():
        G.add_edge(conduit['From_Node'], conduit['To_Node'], length=conduit['Length'])
    # Récupérer les positions des nœuds
    pos = nx.get_node_attributes(G, 'pos')
    # Dessiner le graphe
    
    nx.draw_networkx_nodes(G, pos, node_size=5, node_color='blue')
    nx.draw_networkx_edges(G, pos, edge_color='red', width=0.5)
    
    if show_node_id:
        # Récupérer les positions des étiquettes
        texts = []
        for node, (x, y) in pos.items():
            texts.append(plt.text(x, y, str(int(node)), 
                                  fontsize=5, color='black', ha='right', va='top'))
        # Ajuster les étiquettes pour éviter les chevauchements
        adjust_text(texts, arrowprops=dict(arrowstyle='-', color='gray', ),avoidself=True, )
        
    return fig



def create_gages_map(df_gages, mask_map):

    fig = create_mask_map(mask_map)
    for gage in df_gages["gage_id"]:
        plt.scatter(df_gages["X"], df_gages["Y"],label=f"gage {gage}")
    plt.xlabel('Longitude')
    plt.ylabel('Latitude')
    plt.legend(loc="lower right")
    

    return fig


##### Récupérer les grilles de profondeur d'infiltration
def get_timed_grids(infiltdepth_files=dict, with_title=False):
    grids = []
    for path, file in infiltdepth_files.items():
        if "xml" not in path:
            metadata, data = read_asc_file(map_file=file, with_title=with_title)
            grids.append(data)
    grids_merged = np.stack(grids)
    # Récupération des métadata du premier pas de temps
    return grids_merged, metadata


####  Carte animée de la pronfonfeur d'infiltration
def create_animated_map(grids, metadata, title="Titre", color='blues_r'):
# Coordination spatiale
    x0 = metadata['xllcorner']
    y0 = metadata['yllcorner']
    dx = metadata['cellsize']
    nx = metadata['ncols']
    ny = metadata['nrows']
    x = np.linspace(x0, x0 + nx * dx, nx)
    y = np.linspace(y0, y0 + ny * dx, ny)
    # Valeurs extrèmes pour la colorbar
    maxi = np.nanmax(grids)
    mini = np.nanmin(grids)
    fig = px.imshow(grids,
                    animation_frame=0,
                    origin='upper',
                    aspect="equal",
                    color_continuous_scale=color,
                    title=title,
                    zmax=maxi, zmin=mini,
                    x=x, y=y,
                    binary_string=False,
                    
                    )
    fig.update_layout(
    width=None,
    height=900)
    fig.update_yaxes(autorange="reversed", scaleanchor="x")
    fig.update_coloraxes(colorbar=dict(nticks=10, ticks="outside",ticklen=6, ))
    
    return fig


#### Fonction pour trier les noms de fichier dans le bon ordre xx.1 -> xxx.2 -> xx.10
def natural_key(s):
    return [int(x) if x.isdigit() else x.lower()for x in re.split(r'(\d+)', s)]



##### Choix d'une palette de couleur ####
# with st.expander("Choix des couleurs"):
#     default_palette = ['#3a7535', '#f0f000', '#000000', '#0008ff', '#2eff2e', '#eb4034', '#7a807a',]
#     palette = default_palette.copy()
#     ground_types = [dict_ground.get(key)["name"] for key in dict_ground.keys()]
#     for i in range(0, len(ground_types)):
#         color = st.color_picker(
#             f"Couleur {ground_types[i]}",
#             value=default_palette[i],
#             key=f"color_picker_{ground_types[i]}")
#         palette[i] = color
#     if (len(set(palette))==1):
#         palette = default_palette

def create_soil_map_plotly_express(map_file, dictio,
                                   palette=['#3a7535', '#f0f000', '#000000', '#0008ff', '#2eff2e', '#eb4034', '#7a807a']):
    metadata, data = read_asc_file(map_file)
    data = np.array(data)

    # Coordination spatiale
    x0 = metadata['xllcorner']
    y0 = metadata['yllcorner']
    dx = metadata['cellsize']
    nx = metadata['ncols']
    ny = metadata['nrows']

    x = np.linspace(x0, x0 + nx * dx, nx)
    y = np.linspace(y0, y0 + ny * dx, ny)

    max_key = max(dictio.keys())

    # Construire une color scale DISCRÈTE
    # Exemple : [(0,'#color1'), (1/max,'#color1'), (1/max,'#color2'), (2/max,'#color2'), ...]
    colorscale = []
    for i in dictio:
        c = palette[i-1]
        colorscale.append(((i-1)/max_key, c))
        colorscale.append((i/max_key, c))

    fig = px.imshow(
        data,
        x=x,
        y=y,
        color_continuous_scale=colorscale,
        zmin=1,
        zmax=max_key,
        aspect='equal'
    )
    # On enlève la colorbar continue
    fig.update_coloraxes(showscale=False)
    # Ajout d’une légende catégorielle à part
    for i in dictio:
        fig.add_trace(
            go.Scatter(
                x=[None], y=[None],
                mode='markers',
                marker=dict(size=14, color=palette[i-1]),
                name=dictio[i]['name']
            )
        )
    fig.update_layout(
        title="Carte d'occupation des sols (Plotly Express)",
        autosize = False,
        width=None,
        height=1000,
        xaxis_title="Longitude",
        yaxis_title="Latitude",
        legend=dict(
            title="Type de sol",       # titre de la légende (facultatif)
            x=1,                    # position horizontale (1.02 = juste à droite du graphique)
            y=0.2,                       # position verticale (1 = haut)
            xanchor="right",            # ancrage horizontal de la légende
            yanchor="bottom",             # ancrage vertical de la légende
            bgcolor="rgba(0,0,0,0.5)",  # fond blanc semi-transparent
            bordercolor="black",
            borderwidth=1
        )
    )


    return fig

def create_plotly_map(map_file, title="Titre", color='blues_r'):
    metadata, data = read_asc_file(map_file)
# Coordination spatiale
    x0 = metadata['xllcorner']
    y0 = metadata['yllcorner']
    dx = metadata['cellsize']
    nx = metadata['ncols']
    ny = metadata['nrows']
    x = np.linspace(x0, x0 + nx * dx, nx)
    y = np.linspace(y0, y0 + ny * dx, ny)
    # Valeurs extrèmes pour la colorbar
    maxi = np.nanmax(data)
    mini = np.nanmin(data)
    fig = px.imshow(data,
                    origin='upper',
                    aspect="equal",
                    color_continuous_scale=color,
                    title=title,
                    zmax=maxi, zmin=mini,
                    x=x, y=y,
                    binary_string=False,
                    
                    )
    fig.update_layout(
    autosize = False,
    width=None,
    height=1000,
    xaxis_title="Longitude",
    yaxis_title="Latitude")
    
    fig.update_yaxes(autorange="reversed", scaleanchor="x")
    fig.update_coloraxes(colorbar=dict(nticks=10, ticks="outside",ticklen=6, ))
    
    return fig