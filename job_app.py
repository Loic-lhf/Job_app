# TODO : IA qui classif les offres
# TODO : select fetch from date in app
# $streamlit run job_app.py


#%%## Importations #####
import time
import subprocess
import pandas as pd
import streamlit as st
from datetime import datetime

#%%## Parameters #####
colors = {
    "SFE": "#13a500",
    "CNRS": "#2C2EA0",
    "INRAE": "#019B74",
    "INRIA": "#F83F3F",
    "IRD": "#A503CE",
    "CIRAD": "#CEC000",
    "IFREMER": "#00B4EB",
    "others": "#858585",
}


#%%## Main #####
if __name__ == "__main__":
    try:
        process = subprocess.run(["python", "fetcher.py"], check=True)
    except:
        raise ValueError("Fetcher.py script encountered a bug.")

    # Load the job offers DataFrame
    df_offers = pd.read_csv(
        "last_batch_of_job_offers.csv",
        parse_dates=["Expiration", "Publication"],
        date_format="%Y-%m-%d"
    )

    # Split into published and unpublished offers
    published = df_offers[~df_offers['Publication'].isna()].sort_values(by='Publication', ascending=False)
    unpublished = df_offers[df_offers['Publication'].isna()]

    st.title("Job Offers")

    # Create tabs for the two views
    tab1, tab2 = st.tabs(["Published Offers", "Unpublished Offers"])

    with tab1:
        for _, row in published.iterrows():
            if row['Company'] in colors.keys():
                local_color = colors[row['Company']] 
            else:
                local_color = colors["others"]

            if type(row['Publication']) == float:
                publication_date = "unkown"
            else:
                publication_date = datetime.strptime(row['Publication'][:10], "%Y-%m-%d").date()
            if type(row['Expiration']) == float:
                expiration_date = "unkown"
            else:
                expiration_date = datetime.strptime(row['Expiration'][:10], "%Y-%m-%d").date()

            st.markdown(f"""
            <a href="{row['URL']}" target="_blank">
            <div style="background-color: #e4e4e4; padding: 30px; border: 5px solid {local_color}; border-radius: 12px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; display: flex; flex-direction: column; align-items: left;">
            <h2 style="color: #3498db; font-size: 1.5em; margin-bottom: 10px;">{row['Title']}</h2>
            <p style="color: #000000; font-size: 1em; margin-bottom: 10px;">Company: {row['Company']}</p>
            <p style="color: #808080; font-size: 0.9em; margin-bottom: 10px;">Type: {row['Type']}</p>
            <p style="color: #808080; font-size: 0.9em; margin-bottom: 10px;">Location: {row['Location']}</p>
            <p style="color: #808080; font-size: 0.8em;">Publication: {publication_date}, Expiration: {expiration_date}</p>
            </div>
            </a>
            """, unsafe_allow_html=True)

    with tab2:
        for _, row in unpublished.iterrows():
            if row['Company'] in colors.keys():
                local_color = colors[row['Company']] 
            else:
                local_color = colors["others"]
            if type(row['Publication']) == float:
                publication_date = "unkown"
            else:
                publication_date = datetime.strptime(row['Publication'][:10], "%Y-%m-%d").date()
            if type(row['Expiration']) == float:
                expiration_date = "unkown"
            else:
                expiration_date = datetime.strptime(row['Expiration'][:10], "%Y-%m-%d").date()


            st.markdown(f"""
            <a href="{row['URL']}" target="_blank">
            <div style="background-color: #e4e4e4; padding: 30px; border: 5px solid {local_color}; border-radius: 12px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; display: flex; flex-direction: column; align-items: left;">
            <h2 style="color: #3498db; font-size: 1.5em; margin-bottom: 10px;">{row['Title']}</h2>
            <p style="color: #000000; font-size: 1em; margin-bottom: 10px;">Company: {row['Company']}</p>
            <p style="color: #808080; font-size: 0.9em; margin-bottom: 10px;">Type: {row['Type']}</p>
            <p style="color: #808080; font-size: 0.9em; margin-bottom: 10px;">Location: {row['Location']}</p>
            <p style="color: #808080; font-size: 0.8em;">Publication: {publication_date}, Expiration: {expiration_date}</p>
            </div>
            </a>
            """, unsafe_allow_html=True)