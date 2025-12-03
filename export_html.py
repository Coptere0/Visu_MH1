######
#Exporter les maps et les graphs MH en html
# Objectif : lancer ce script à la suite du calul MH sur le serveur
######

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os
import re
import map_creation as mc



################################################################################################################
#                                               SCRIPT                                                         #
################################################################################################################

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
elev_map = mc.create_plotly_map(input_paths.get("ELEVATION"), title="ELEVATION", color="Rainbow")
elev_map.write_html(r"export\elev_map.html")
# Map storage depth
storage_depth_map = mc.create_plotly_map(input_paths.get("STORAGE_DEPTHS"), title="STORAGE_DEPTHS", color="Rainbow")
storage_depth_map.write_html(r"export\storage_depth_map.html")
# Map animée waterdepth
water_depth_path = os.path.dirname(output_paths.get("WATER_DEPTH"))
water_depth_files = [os.path.join(water_depth_path, f) for f in os.listdir(water_depth_path) if os.path.isfile(os.path.join(water_depth_path, f))]
water_depth_files = [f for f in water_depth_files if "waterdepth" in f]
water_depth_files = sorted(water_depth_files, key=lambda f: mc.natural_key(f))  # Tri pour l'ordre naturel !!!!! Sinon les frames ne sont pas dans le bon ordre
water_depth_grids, water_depth_meta = mc.get_timed_grids(water_depth_files, with_title=False)
water_depth_animated_map = mc.create_animated_map(grids=water_depth_grids,metadata=water_depth_meta, color="Rainbow" )
water_depth_animated_map.write_html(r"export\water_depth_animated_map.html")
# Map animée infiltration
infiltration_depth_path = os.path.dirname(output_paths.get("INFILTRATION_DEPTH"))
infiltration_depth_files = [os.path.join(infiltration_depth_path, f) for f in os.listdir(infiltration_depth_path) if os.path.isfile(os.path.join(infiltration_depth_path, f))]
infiltration_depth_files = [f for f in infiltration_depth_files if "infiltdepth" in f]
infiltration_depth_files = sorted(infiltration_depth_files, key=lambda f: mc.natural_key(f))
infiltration_depth_grids, infiltration_depth_meta = mc.get_timed_grids(infiltration_depth_files, with_title=False)
infiltration_depth_animated_map = mc.create_animated_map(grids=infiltration_depth_grids,metadata=infiltration_depth_meta, color="Rainbow" )
infiltration_depth_animated_map.write_html(r"export\infiltration_depth_animated_map.html")




