#%%## Importations #####
import warnings
warnings.filterwarnings("ignore")  # Suppress UserWarnings

import pandas as pd
from tqdm import tqdm

import streamlit as st
import streamlit.components.v1 as stc  # Import stc for using HTML components directly


from funcs import Bcolors
from funcs import (sfe_list, reseautee_list, cnrs_list, inrae_list, 
    inria_list, ird_list, cirad_list, euraxess_list, ifremer_list, 
    specifics_list)
from funcs import concours_alert



#%%## Parameters #####
cities_to_exclude = [
    "perpignan", "paris", "marseille", "le-de-France", "cergy", "yvelines",
    "seine-saint-denis", "hauts-de-seine", "st etienne", "gif sur yvette",
    "palaiseau", "lens"
    ]
cities_to_exclude = []
types_to_exclude = ["Intérim"]
date_cutoff = input("Cutoff date for fetching offers? (format: YYYY-MM-DD) ")

keywords_to_exclude = [
    "architect", "archeo", "archaeo", "technico", "technici", "responsab", 
    "assistant", "service civique", "volontariat", "benevol", "petrol",
    "formation", "cloud", "manager", "coordinati", "phys", "appui a",
    "chimi", "chemi", "protein", "de projet", "de support", "legal",
    "des territoires", "biologi", "biology", "cereales", "genom", "genet",
    "pesticide", "intrant", "pedolo", "aux environnements", "genie civil",
    "ecotoxic", "vsc", "sc ", "delegation", "materia", "zones humides",
    "spectroscop", "phylogen", "prehisto", "econom", "electro", "psycho",
    "ciliogenese", "matrice", "nano", "justice", "administra", "neel",
    "religi", "particule", "marche", "denree", "l2c", "molecul", "neurmorph",
    "umr7323", "umr8173", "uar3331", "umr8209", "matiere", "umr7646",
    "upr841", "umr7023", "embryo", "umr7638", "de produit", "infini",
    "politi", "thermi", "financ", "umr7253", "umr7252", "umr7289",
    "umr8135", "umr5549", "des systemes", "atom", "uar3470", "totalenergies",
    "umr5229", "meta", "roboti", "equation", "proche-orient", "umr7061",
    "georgiatech", "ecophyto", "essais agro", "assainissement",
    "amenagement du territoire", "d unite", "homeostas", "interoperab",
    "benchmark", "quantum", "quantique", "systeme & reseau", "formal methods",
    "methodes formelles", "stag", "flux", "p2p", "flow", "partena", 
    "cyber", "alternant", "composabilit", "hawen", "resource allocation",
    "elasticit", "magneti", "server & infra", "continuous integration",
    "shapash", "these", "robustness", "radiat", "theor", "inverse", 
    "poste de travail", "genre", "industrial", "operation", "phd position"
    
]
keywords_to_keep = [
    "ecolog", "foret", "forest", "acousti", 
    "teledetection", "environnement", "environment", "environement",
    "data", "donnee", "ingenieur", "post", " ia", "ia ", "etude", 
    "changement", "climat", "pl@ntnet", "ai ", " ai", "epidemio",
    "agro", "neuron", "reseau", "develop", "animal", "machine learning",
    "chercheur", "model", "research"
]


#%%## Main #####
# Import all job offers
functions = [sfe_list, cnrs_list, inrae_list, inria_list, ird_list, cirad_list, euraxess_list, ifremer_list, specifics_list] 
names = ["SFE", "CNRS", "INRAE", "INRIA", "IRD", "CIRAD", "Euraxess", "IFREMER", "others"] 

for function, name in tqdm(zip(functions, names), leave=False, desc="Fetching offers", total=10):
    tqdm.write(f"Treating {name} offers...")
    if name == "SFE": # initialisation of the df
        df_offers = function(date_cutoff)
    elif name in ["INRAE", "INRIA", "IRD", "others"]:
        df_offers = pd.concat([df_offers, function()])
    else:
        df_offers = pd.concat([df_offers, function(date_cutoff)])
    tqdm.write(f"Table currently has {len(df_offers)} rows.\n")
tqdm.write(f"{Bcolors.OKGREEN}Successfully imported all job offers{Bcolors.ENDC}.\n")

concours_alert()

# Remove a maximum of useless offers
for city in cities_to_exclude:
    mask = df_offers['Location'].str.contains(city, case=False)
    mask = mask.fillna(False)
    df_offers = df_offers[~mask]
for tte in types_to_exclude:
    mask = df_offers['Type'].str.contains(tte, case=False)
    mask = mask.fillna(False)
    df_offers = df_offers[~mask]

# Keep only offers that have the following keywords
mask = df_offers['Title'].str.contains("é", case=False)
for keyword in keywords_to_keep:
    mask = mask + df_offers['Title'].str.contains(keyword, case=False)
df_offers = df_offers[mask] 

# Exclude offers that don't have the following keywords
for keyword in keywords_to_exclude:
    mask = df_offers['Title'].str.contains(keyword, case=False)
    mask = mask.fillna(False)
    df_offers = df_offers[~mask]

print(f"\nDisplaying {len(df_offers)} offers.")

# Save the remaining offers
df_offers.to_csv("last_batch_of_job_offers.csv")
