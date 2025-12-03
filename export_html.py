######
#Exporter les maps et les graphs MH en html
# Objectif : lancer ce script à la suite du calul MH sur le serveur
######

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
import re

# Récupération des chemins d'accès dans le fichier surface





#### Lecture des fichier map .asc ####
# INPUT :
# - chemin d'accès du fichier
# - with_title : présence d'une première ligne type titre ou commentaire
# OUTPUT 
# - metadata : dict avec les informations sur la carte :
#               - Titre
#               - ncols, nrows
#               - xllcorner, yllcorner
#               - cellsize
#               - NODATA_value
# - data : array

def read_asc_file(file_path, with_title=True):
    with open(file_path, 'r') as f:
        # Ignorer la première ligne (vide ou commentaire)
        if with_title: 
            f.readline()
        metadata_lines = [f.readline().strip() for _ in range(6)]
        # Lire les données restantes avec genfromtxt
        data = np.genfromtxt(f, filling_values=-9999)  # Gère les valeurs manquantes
        data = data.astype(float)
        data = np.where(data==-9999,np.nan, data)
        # Extraire les métadonnées
        metadata = {}
        for line in metadata_lines:
            key, value = line.split()
            metadata[key] = float(value) if '.' in value else int(value)

        return metadata, data

### Créer le dctionnaire des sols et landuses
#
#
# diction : {1:{"name": Forest, "conductivity": , "capilary_suction", "moisture_deficit": },}
def create_dict_ground(general_input):
    lines = general_input.splitlines()  # Diviser en lignes
    soils = []
    nsoils = 0
    start_index = None

    # 1) Trouver la ligne "NSOILS"
    for i, line in enumerate(lines):
        if line.startswith("NSOILS"):
            # Exemple : "NSOILS 7"
            nsoils = int(line.split()[1])
            start_index = i + 1
            break

    # 2) Lire les nsoils lignes suivantes
    for idx in range(nsoils):
        raw = lines[start_index + idx].strip()

        # On découpe en limitant à 4 éléments max :
        # (conductivity, capilary suction, moisure deficit, nom complet)
        cond, cap_suct, moist_def, name = raw.split(maxsplit=3)

        soils.append({
            "id": idx+1,  # ordre d'apparition
            "conduction": float(cond),
            "cap_suction": float(cap_suct),
            "moisture_def": float(moist_def),
            "name": name
        })
    soil_param_by_id = {s["id"]: s for s in soils}
         # 1) Trouver la ligne "NLANDS"
    for i, line in enumerate(lines):
        if line.startswith("NLANDS"):
            # Exemple : "NLANDS 7"
            nland = int(line.split()[1])
            start_index = i + 1
            break
    # 2) Lire les nsoils lignes suivantes
    for idx in range(nland):
        raw = lines[start_index + idx].strip()
        # On découpe en limitant à 4 éléments max :
        # (manning, interception depth, nom complet)
        manning, intercept_depth, name = raw.split(maxsplit=2)
        soil_param_by_id.get(idx+1)["manning"] = manning
        soil_param_by_id.get(idx+1)["intercept_depth"] = intercept_depth
    return soil_param_by_id


#### Création de la carte d'occupation des sols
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

#### Création des autres cartes (pluie, élévation, infitraiton, ruisselement)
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

#### Récupérer les grilles
def get_timed_grids(grid_files, with_title=False):
    grids = []
    for file in grid_files:
        if "xml" not in file:
            metadata, data = read_asc_file(file, with_title=with_title)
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

def natural_key(s):
    return [int(x) if x.isdigit() else x.lower()for x in re.split(r'(\d+)', s)]
################################################################################################################
#                                               SCRIPT                                                         #
################################################################################################################
def main():
    # Création du dossier export
    if "export" not in os.listdir():
        os.mkdir('export')
    # LEcture general input
    general_input_path = r"Inputs\general_input.txt"
    with open(general_input_path, "r") as f:
        lines = [line.strip() for line in f if line.strip()]# Diviser en lignes
    general_input = {}
    for line in lines:
        key, value = line.split(maxsplit=1)  # Séparation en clé et valeur (1ère espace seulement)
        general_input[key.strip()] = value.strip()


    #Lecture surface file pour connaitre les chemins des ficgiers INPUT et OUTPUT
    with open(general_input.get("Surface_File"), "r") as f:
        lines = [f.readline().strip() for line in f]# Diviser en lignes

    input_path_lines = [line for line in lines if "Inputs/" in line]
    output_path_lines = [line for line in lines if "Outputs/" in line]
    input_paths = {key.strip(): value.strip() for key,value in [line.split(' ', maxsplit=1) for line in input_path_lines] }
    output_paths = {key.strip(): value.strip() for key,value in [line.split(' ', maxsplit=1) for line in output_path_lines] }

    # Map élévation
    elev_map = create_plotly_map(input_paths.get("ELEVATION"), title="ELEVATION", color="Rainbow")
    elev_map.write_html(r"export\elev_map.html")
    # Map storage depth
    storage_depth_map = create_plotly_map(input_paths.get("STORAGE_DEPTHS"), title="STORAGE_DEPTHS", colr="Rainbow")
    storage_depth_map.write_html(r"export\storage_depth_map.html")
    # Map animée waterdepth
    water_depth_path = os.path.dirname(output_paths.get("WATER_DEPTH"), title="WATER_DEPTH")
    water_depth_files = [os.path.join(water_depth_path, f) for f in os.listdir(water_depth_path) if os.path.isfile(os.path.join(water_depth_path, f))]
    water_depth_files = [f for f in water_depth_files if "waterdepth" in f]
    water_depth_files = sorted(water_depth_files, key=lambda f: natural_key(f))  # Tri pour l'ordre naturel !!!!! Sinon les frames ne sont pas dans le bon ordre
    water_depth_grids, water_depth_meta = get_timed_grids(water_depth_files, with_title=False)
    water_depth_animated_map = create_animated_map(grids=water_depth_grids,metadata=water_depth_meta, color="Rainbow" )
    water_depth_animated_map.write_html(r"export\water_depth_animated_map.html")
    # Map animée infiltration
    infiltration_depth_path = os.path.dirname(output_paths.get("INFILTRATION_DEPTH"))
    infiltration_depth_files = [os.path.join(infiltration_depth_path, f) for f in os.listdir(infiltration_depth_path) if os.path.isfile(os.path.join(infiltration_depth_path, f))]
    infiltration_depth_files = [f for f in infiltration_depth_files if "infiltdepth" in f]
    infiltration_depth_files = sorted(infiltration_depth_files, key=lambda f: natural_key(f))
    infiltration_depth_grids, infiltration_depth_meta = get_timed_grids(infiltration_depth_files, with_title=False)
    infiltration_depth_animated_map = create_animated_map(grids=infiltration_depth_grids,metadata=infiltration_depth_meta, color="Rainbow" )
    infiltration_depth_animated_map.write_html(r"export\infiltration_depth_animated_map.html")




