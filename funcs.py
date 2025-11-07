# TODO : try to fetch all expiration dates

#%%## Importations #####
import re
import time
import pandas as pd
from tqdm import tqdm
from datetime import datetime, timedelta

import io
import requests
from bs4 import BeautifulSoup

from selenium import webdriver
from selenium.webdriver.chrome.service import Service 
from webdriver_manager.chrome import ChromeDriverManager 


#%%## Functions #####
class Bcolors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'

def strip_accents(text):
    if type(text) != str:
        return 'none'
    
    text = text.lower()

    # others
    text = text.replace("œ", "oe").replace("'", " ").replace("`", " ").replace("ʼ", " ")
    text = text.replace("ã©", "e").replace("â€™", " ").replace("ã¨", "a")
    text = text.replace("ãž", "i").replace("ã´", "o")

    # accents
    text = text.replace("à", "a").replace("ä", "a").replace("â", "a").replace("ã", "a")
    text = text.replace("è", "e").replace("é", "e").replace("ê", "e").replace("ë", "e")
    text = text.replace("ö", "o").replace("ô", "o")
    text = text.replace("ï", "i").replace("î", "i")
    text = text.replace("ù", "u").replace("û", "u").replace("ü", "u")

    # emojis 
    emoji_pattern = re.compile("["
            u"\U0001F600-\U0001F64F"  # emoticons
            u"\U0001F300-\U0001F5FF"  # symbols & pictographs
            u"\U0001F680-\U0001F6FF"  # transport & map symbols
            u"\U0001F1E0-\U0001F1FF"  # flags (iOS)
                            "]+", flags=re.UNICODE)
    text = emoji_pattern.sub(r'', text)

    return str(text).strip()

def sfe_list(fetch_since, verbose=False):
    """
    fetch_since : string
        Date with format YYYY-MM-DD. 
        Fetches all job posts from this date to today (inclusive)
    verbose : boolean
    -------
    Summary :
        Searches for all job offers in the SFE ecology list.
        Excludes internships, workshops/courses, events, conference, phd. 
    """
    # url = "https://sfecologie.org/sfecodiff/rechercher-dans-les-offres/?excludeExpired=Exclure+les+annonces+dont+la+date+de+validit%C3%A9+est+d%C3%A9pass%C3%A9e"
    url = "https://sfecologie.org/sfecodiff/rechercher-dans-les-offres"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")
    jobs = {}
    job_count = 0
    exit_all = False

    # get number of pages
    max_pages = int(soup.find_all("strong")[0].get_text().split("/")[1])

    # loop on the max number of pages
    for n_page in tqdm(range(1, max_pages+1), desc="page", leave=False, disable=(not verbose)):
        url = f"https://sfecologie.org/sfecodiff/rechercher-dans-les-offres/page/{n_page}/?excludeExpired=Exclure+les+annonces+dont+la+date+de+validit%C3%A9+est+d%C3%A9pass%C3%A9e"

        # fetch all job posts
        page = requests.get(url)
        soup = BeautifulSoup(page.content, "html.parser")
        for offer in tqdm(soup.find_all("div", class_="search-offre"), desc="offer", leave=False, disable=(not verbose)):
            # Exclude useless offers
            if offer.find_all("td")[-3].get_text() in ["master", "workshop/course", "event", "phd", "conference", "Communauté"]:
                continue

            # Exclude sneaky useless offers
            if "stage" in offer.find_all("h4")[0].get_text().lower():
                continue

            # Check publication date
            sub_soup = BeautifulSoup(requests.get(offer.find_all("a")[0].get('href')).content, "html.parser")
            publication = sub_soup.find_all("div", class_="et_post_meta_wrapper")[0].find_all("div")[1].get_text().split(":")[-1].strip()
            expiration = sub_soup.find_all("div", class_="et_post_meta_wrapper")[0].find_all("div")[10].get_text().split(":")[-1].strip()

            # Exit all loops if out of date.
            if datetime.strptime(publication, "%d/%m/%Y") < datetime.strptime(fetch_since, "%Y-%m-%d"):
                exit_all=True
                break
            
            # Add it to the list
            job_count += 1
            jobs[f"SFE-{job_count}"] = {
                "Title": strip_accents(offer.find_all("h4")[0].get_text()),
                "Company": "SFE",
                "Type": strip_accents(offer.find_all("td")[-3].get_text()),
                "Location": strip_accents(offer.find_all("td")[-4].get_text()),
                "URL": offer.find_all("a")[0].get('href'),
                "Publication": datetime.strftime(datetime.strptime(publication, "%d/%m/%Y"), "%Y-%m-%d"),
                "Expiration": 'NA',
            }

        if exit_all:
            break

    return pd.DataFrame.from_dict(jobs, orient='index')

def reseautee_list(fetch_since, verbose=False):
    """
    fetch_since : string
        Date with format YYYY-MM-DD. 
        Fetches all job posts from this date to today (inclusive)
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the reseau-tee website.
        Excludes internships.
    """
    headers = {"user-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:143.0) Gecko/20100101 Firefox/143.0"}
    url = f"https://www.reseau-tee.net/espace-candidats-offres.php"
    page = requests.get(url, headers=headers)
    soup = BeautifulSoup(page.content, "html.parser")
    jobs = {}
    job_count = 0
    exit_all = False

    # loop on the max number of pages (20 by default)
    for n_page in tqdm(range(201), desc="page", leave=False, disable=(not verbose)):
        url = f"https://www.reseau-tee.net/espace-candidats-offres.php?page={n_page}#tab"
        page = requests.get(url, headers=headers)
        soup = BeautifulSoup(page.content, "html.parser")

        # fetch all job posts
        for offer in tqdm(soup.find_all("div", class_="blocOffre row"), desc="offer", leave=False, disable=(not verbose)):
            title = " ".join([s for s in offer.find_all("div", class_="text-bold f18")[0].get_text().split(" ") if s!=''][1:])[:-2]
            if title.endswith("..."):
                # fetch full title from offer
                offer_page = requests.get("https://www.reseau-tee.net/"+offer.parent.get("href"), headers=headers)
                offer_soup = BeautifulSoup(offer_page.content, "html.parser")
                title = offer_soup.find("h2").get_text().split("#")[0].strip()

            # Exclude useless offers
            if "stag" in title.lower():
                continue

            # Check publication date
            publication = offer.find_all("small")[0].get_text().split(" ")[0]
            # skip if no publication date
            if publication == '':
                continue
            # Exit all loops if out of date.
            if datetime.strptime(publication, "%d-%m-%Y") < datetime.strptime(fetch_since, "%Y-%m-%d"):
                exit_all=True
                break
            
            # Add it to the list
            job_count += 1
            jobs[f"TEE-{job_count}"] = {
                "Title": strip_accents(title),
                "Company": strip_accents(" ".join([s for s in offer.find_all("span")[0].get_text().split(" ") if s!=''][1:])[:-2]),
                "Type": "job",
                "Location": strip_accents(offer.find_all("div", class_="col-sm-2")[-2].get_text()[1:]),
                "URL": "https://www.reseau-tee.net/"+offer.parent.get("href"),
                "Publication": datetime.strptime(publication, "%Y-%m-%d"),
                "Expiration": "NA"
            }
        
        if exit_all:
            break

    return pd.DataFrame.from_dict(jobs, orient='index')

def cnrs_list(fetch_since):
    """
    fetch_since : string
        Date with format YYYY-MM-DD. 
        Fetches all job posts from this date to today (inclusive)
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the CNRS website.
        Excludes internships, PhD and NOEMI.
    """
    headers = {"user-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:143.0) Gecko/20100101 Firefox/143.0"}
    url = "https://emploi.cnrs.fr/Offres.aspx"
    page = requests.get(url, headers=headers)
    soup = BeautifulSoup(page.content, "html.parser")

    df = pd.read_html(str(soup.find_all("table")), parse_dates=["Date de parution"])[0]
    df["Date de parution"] = pd.to_datetime(df["Date de parution"], format="%d/%m/%Y") # just to be sure you know ? I have seen bugs sometimes idk why.

    # get all links separatly
    links = ["https://emploi.cnrs.fr"+link.get("href") for link in soup.find_all("table")[0].find_all("a", itemprop="url")]
    df["Links"] = links
    df["Company"] = "CNRS"
    df["Expiration"] = "NA"

    # Remove out of date offers
    df.drop(df[df["Date de parution"] < datetime.strptime(fetch_since, "%Y-%m-%d")].index, inplace=True)

    # Exlude useless job types
    df.drop(df[df.Type == "Mobilité Interne (NOEMI)"].index, inplace=True)
    df.drop(df[df.Type == "CDD Doctorant"].index, inplace=True)
    df.drop(df[df.Type == "Convention de stage"].index, inplace=True)

    # Replace names
    df = df.rename(columns={
        'Intitulé / Unité': 'Title',
        'Type': 'Type',
        'Lieu de travail': 'Location',
        'Links': 'URL',
        'Date de parution': 'Publication', 
        })

    df.drop(["Bassin d'emploi"], axis=1, inplace=True)

    # strip accents
    df["Title"] = df["Title"].apply(lambda x: strip_accents(x))
    df["Type"] = df["Type"].apply(lambda x: strip_accents(x))
    df["Location"] = df["Location"].apply(lambda x: strip_accents(x))

    return df
    
def inrae_list(verbose=False):
    """
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the INRAE website.
        Needs access to a graphical interface to work, will need to be worked around later if I have faith.
    """
    jobs = {}
    job_count = 0
    exit_all = False

    url = "https://jobs.inrae.fr/listingOffre?inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B0%5D=Mission%20temporaire&inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B1%5D=Postdoc&inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B2%5D=CDI"
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    time.sleep(.5)  # Wait to load page
    soup = BeautifulSoup(driver.page_source, 'html.parser')


    total_offers = int(soup.find_all("h2", id="paging")[0].get_text().strip().split(" ")[0])
    total_pages = total_offers//9 + (1 if (total_offers%9 > 0) else 0)

    for n_page in tqdm(range(1,total_pages+1), desc="page", leave=False, disable=(not verbose)):
        if n_page > 1:
            url = f"https://jobs.inrae.fr/listingOffre?inrae_prod_created_date_desc%5Bpage%5D={n_page}&inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B0%5D=CDI&inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B1%5D=Postdoc&inrae_prod_created_date_desc%5BrefinementList%5D%5Bfield_offer_agreement%5D%5B2%5D=Mission%20temporaire"
            driver.get(url)
            time.sleep(.5)  # Wait to load page
            soup = BeautifulSoup(driver.page_source, 'html.parser')

        for offer in tqdm(soup.find_all("a", class_="Cardjob"), desc="offer", leave=False, disable=(not verbose)):
            try:
                title = offer.find_all("strong")[0].find_all("span")[1].get_text().strip()
            except IndexError:
                title = offer.find_all("strong")[0].find_all("span")[0].get_text().strip()
            offer_url = "https://jobs.inrae.fr/"+offer.get("href")
            
            # There are no publication date available for this website
            # Alternative : using limit date (an offer should be available to candidate)
            offer_page = requests.get(offer_url)
            offer_soup = BeautifulSoup(offer_page.content, "html.parser")
            
            expiration = offer_soup.find_all("div", class_="Box-body")[1].find_all('li')[-1].get_text().split(":")[1].strip()
           
            # Add it to the list
            job_count += 1
            jobs[f"INRAE-{job_count}"] = {
                "Title": strip_accents(title),
                "Company": "INRAE",
                "Type": strip_accents(offer.find_all("span")[2].get_text().strip()),
                "Location": strip_accents(" ".join([s for s in offer.find_all("span")[3].get_text().split(" ") if s!='']).replace("\n", "")),
                "URL": offer_url,
                "Publication": "NA",
                "Expiration": datetime.strftime(datetime.strptime(expiration, "%d/%m/%Y"), "%Y-%m-%d")
            }
        
        if exit_all:
            break

    return pd.DataFrame.from_dict(jobs, orient='index')

def inria_list(verbose=False):
    """
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the inria website.
        Excludes internships and phd.
    """
    url = "https://jobs.inria.fr/public/classic/fr/offres#paginate-1"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")
    
    jobs = {}
    job_count = 0
    offers_soup = soup.find("ul", id="list-results").find_all("li", class_="media list-group list-group-item resultats")

    for offer in tqdm(offers_soup, desc="offer", leave=False, disable=(not verbose)):
        title = " ".join([s for s in offer.find("a", class_="list-offres-link a-inria").get_text().split(" ")[1:-1] if s!=''])
        # Exclude useless offers
        if "internship" in title.lower():
            continue
        if "phd position" in title.lower():
            continue

        # Sometimes, they are hidden
        sub_url = "https://jobs.inria.fr"+offer.find("a").get("href")
        sub_soup = BeautifulSoup(requests.get(sub_url).content, "html.parser")
        job_type = sub_soup.find_all("p", class_="list-group-item-text")[0].get_text().strip().split(" ")[-1].strip().lower()
        if "stage" in job_type:
            continue

        # Add it to the list
        job_count += 1
        jobs[f"INRIA-{job_count}"] = {
            "Title": strip_accents(title),
            "Company": "INRIA",
            "Type": job_type,
            "Location": strip_accents(offer.find_all("li")[1].get_text().split(":")[1][1:].replace("\n", "").strip()),
            "URL": sub_url,
            "Publication": "NA",
            "Expiration": datetime.strptime(offer.find("time").get_text(), "%Y-%m-%d"),
        }
    
    return pd.DataFrame.from_dict(jobs, orient='index')

def ird_list(verbose=False):
    """
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the ird website.
        Excludes internships, VIA and internal mobilities.
    """
    url = "https://emploi-recrutement.ird.fr/offre-de-emploi/liste-offres.aspx"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")
    jobs = {}
    job_count = 0

    # get number of pages
    total_offers = int(soup.find("span", id="ctl00_ctl00_corpsRoot_corps_PaginationLower_TotalOffers").get_text().split(" ")[0])
    total_pages = total_offers//12 + (1 if total_offers%12>0 else 0)

    for n_page in tqdm(range(1,total_pages+1), desc="page", leave=False, disable=(not verbose)):
        if n_page>1:
                url = f"https://emploi-recrutement.ird.fr/offre-de-emploi/liste-offres.aspx?page={n_page}"
                page = requests.get(url)
                soup = BeautifulSoup(page.content, "html.parser")
        
        for offer in soup.find_all("div", class_="ts-offer-card Layer"):
            offer_url = "https://emploi-recrutement.ird.fr"+offer.get("onclick")[15:-2]
            offer_page = requests.get(offer_url)
            offer_soup = BeautifulSoup(offer_page.content, "html.parser")

            offer_type = offer_soup.find("p", id="fldoffer_customcodetablevalue2").get_text()
            expiration = datetime.strptime(offer_soup.find("p", id="fldoffer_date1").get_text(), "%d/%m/%Y")

            # Exclude 
            if "mobilité interne"==offer_type.lower():
                continue
            if "via" in offer_type.lower():
                continue
            if "stage" in offer_type.lower():
                continue


            # Add it to the list
            job_count += 1
            jobs[f"IRD-{job_count}"] = {
                "Title": strip_accents(offer_soup.find("h1").get_text().strip()),
                "Company": "IRD",
                "Type": strip_accents(offer_type),
                "Location": strip_accents(offer_soup.find("p", id="fldlocation_shorttext1").get_text()),
                "URL": offer_url,
                "Publication": "NA",
                "Expiration": datetime.strftime(expiration, "%Y-%m-%d"),
            }

    return pd.DataFrame.from_dict(jobs, orient='index')

def cirad_list(fetch_since, verbose=False):
    """
    fetch_since : string
        Date with format YYYY-MM-DD. 
        Fetches all job posts from this date to today (inclusive)
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the reseau-tee website.
        Excludes internships and voluntary posts.
    """
    url = "https://recrutement.cirad.fr/accueil.aspx"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")
    jobs = {}
    job_count = 0

    offers = soup.find_all("li", class_="ts-offer-list-item offerlist-item")
    for offer in tqdm(offers, desc="offer", leave=False, disable=(not verbose)):
        offer_type = offer.find_all("li")[2].get_text()

        # Exclude
        if "volontariat" == offer_type.lower():
            continue
        if "stage" == offer_type.lower():
            continue
        
        # Check if out of date
        publication = datetime.strptime(offer.find_all("li")[1].get_text(), "%d/%m/%Y")
        if publication < datetime.strptime(fetch_since, "%Y-%m-%d"):
            continue

        job_count += 1
        jobs[f"IRD-{job_count}"] = {
            "Title": strip_accents(offer.find("h3").get_text().strip()),
            "Company": "CIRAD",
            "Type": strip_accents(offer_type),
            "Location": strip_accents(offer.find_all("li")[-1].get_text()),
            "URL": offer.find("a").get("href"),
            "Publication": datetime.strftime(publication, "%Y-%m-%d"),
            "Expiration": "NA",
        }
    
    return pd.DataFrame.from_dict(jobs, orient='index')

def euraxess_list(fetch_since, verbose=False):
    """
    fetch_since : string
        Date with format YYYY-MM-DD. 
        Fetches all job posts from this date to today (inclusive)
    verbose : boolean
    -------
    Summary :
        Searches for all job offers on the Euraxess website.
        Selects only job offers, no internship or others.
    """
    headers = {"user-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:143.0) Gecko/20100101 Firefox/143.0"}
    url = "https://euraxess.ec.europa.eu/jobs/search?keywords=inserm&f%5B0%5D=job_country%3A793&f%5B1%5D=job_research_field%3A2&f%5B2%5D=job_research_field%3A4&f%5B3%5D=job_research_field%3A39&f%5B4%5D=job_research_field%3A78&f%5B5%5D=job_research_field%3A172&f%5B6%5D=job_research_field%3A195&f%5B7%5D=job_research_field%3A197&f%5B8%5D=job_research_field%3A300&f%5B9%5D=job_research_field%3A311&f%5B10%5D=job_research_field%3A410&f%5B11%5D=job_research_field%3A6038&f%5B12%5D=positions%3Aother_positions&f%5B13%5D=positions%3Aphp_positions&f%5B14%5D=positions%3Apostdoc_positions&f%5B15%5D=positions%3Aresearch_support_positions&sort%5Bname%5D=created&sort%5Bdirection%5D=DESC"
    page = requests.get(url, headers=headers)
    soup = BeautifulSoup(page.content, "html.parser")
    jobs = {}
    job_count = 0
    exit_all = False

    total_pages = int(soup.find_all("a", class_="ecl-link ecl-link--standalone ecl-pagination__link")[-1].get_text())

    for n_page in tqdm(range(total_pages), desc="page", leave=False, disable=(not verbose)):
        if n_page>0:
            url = f"https://euraxess.ec.europa.eu/jobs/search?keywords=inserm&f%5B0%5D=job_country%3A793&f%5B1%5D=job_research_field%3A2&f%5B2%5D=job_research_field%3A4&f%5B3%5D=job_research_field%3A39&f%5B4%5D=job_research_field%3A78&f%5B5%5D=job_research_field%3A172&f%5B6%5D=job_research_field%3A195&f%5B7%5D=job_research_field%3A197&f%5B8%5D=job_research_field%3A300&f%5B9%5D=job_research_field%3A311&f%5B10%5D=job_research_field%3A410&f%5B11%5D=job_research_field%3A6038&f%5B12%5D=positions%3Aother_positions&f%5B13%5D=positions%3Aphp_positions&f%5B14%5D=positions%3Apostdoc_positions&f%5B15%5D=positions%3Aresearch_support_positions&sort%5Bname%5D=created&sort%5Bdirection%5D=DESC&page={n_page}"
            page = requests.get(url, headers=headers)
            soup = BeautifulSoup(page.content, "html.parser")
        
        for offer in tqdm(soup.find_all("div", id="job-teaser-content"), desc="offer", leave=False, disable=(not verbose)):
            publication = offer.find_all("li", class_="ecl-content-block__primary-meta-item")[1].get_text()[11:]
            publication_date = datetime.strptime(publication, "%d %B %Y")

            if publication_date < datetime.strptime(fetch_since, "%Y-%m-%d") :
                exit_all=True
                break

            job_count += 1
            jobs[f"EU-{job_count}"] = {
                "Title": strip_accents(offer.find("h3").get_text()),
                "Company": strip_accents(offer.find("a").get_text()),
                "Type": strip_accents(offer.find("span").get_text()),
                "Location": strip_accents(" ".join(offer.find("div", class_="ecl-text-standard ecl-u-d-flex ecl-u-flex-column").get_text().strip().split(", ")[1:])),
                "URL": "https://euraxess.ec.europa.eu"+offer.find("h3").find("a").get("href"),
                "Publication": datetime.strftime(publication_date, "%Y-%m-%d"),
                "Expiration": datetime.strftime(datetime.strptime(offer.find("time").get_text().split(" - ")[0], "%d %b %Y"), "%Y-%m-%d"),
            }

        if exit_all:
            break

    return pd.DataFrame.from_dict(jobs, orient='index')

def ifremer_list(fetch_since, verbose=False):
    url = "https://www.hellowork.com/fr-fr/entreprises/ifremer-9336.html#offres-emploi"

    options = webdriver.ChromeOptions()
    options.add_argument('--headless')  
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.get(url)
    time.sleep(1)  # Wait to load page
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    jobs = {}
    job_count = 0

    offers = soup.find_all("div", class_="tw-group tw-relative tw-h-full tw-bg-white tw-rounded-sm tw-border tw-border-grey-100 tw-transition-border-color tw-cursor-pointer hover:tw-border-grey-500 focus-within:tw-outline focus-within:tw-transition-none tw-duration-100")
    for offer in tqdm(offers, desc="offer", leave=False, disable=(not verbose)):
        if offer.find("div", class_="tw-mt-4 sm:tw-mt-3 tw-typo-s-bold tw-text-warning-400") is not None:
            # out of date offer
            continue
    
        # Publication date (obv they HAVE TO make it complicated)
        text_date = offer.find("div", class_="tw-typo-s tw-text-grey-500 tw-pl-1 tw-pt-1").get_text().split(" ")
        int_date = (0 if text_date[-1]!="jours" else int(text_date[-2]))
        publication_date = datetime.today()-timedelta(days=int_date)

        if publication_date < datetime.strptime(fetch_since, "%Y-%m-%d"):
            continue

        job_count += 1
        jobs[f"IFR-{job_count}"] = {
            "Title": strip_accents(offer.find("a").get_text().strip()),
            "Company": "IFREMER",
            "Type": strip_accents(offer.find_all("div", class_="tw-readonly tw-tag-secondary-s tw-w-fit tw-border-0")[1].get_text().strip()),
            "Location": strip_accents(offer.find("div", class_="tw-readonly tw-tag-secondary-s tw-w-fit tw-border-0").get_text().strip()),
            "URL": "https://www.hellowork.com"+offer.find("a").get("href"),
            "Publication": datetime.strftime(publication_date, "%Y-%m-%d"),
            "Expiration": "NA",
        }
        
    return pd.DataFrame.from_dict(jobs, orient='index')

# TODO : France Energies Marines quand il y aura des posts pour coder
# TODO : MNHN quand je n'y serais plus, sinon c'est bizarre en vrai
def specifics_list():
    """
    Summary:
        A function to fetch job offers from PlantNet and CREA specific websites.
    """
    jobs = {}
    job_count = 0

    # PLANTNET
    url = "https://plantnet.org/jobs/"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")

    offers = soup.find_all("ul", class_="wp-block-list")[1].find_all("li")
    for offer in offers:
        job_count += 1
        jobs[f"SPE-{job_count}"] = {
            "Title": strip_accents(offer.get_text()[:-10]),
            "Company": "PLANTNET",
            "Type": "Job",
            "Location": "Montpellier",
            "URL": offer.find("a").get("href"),
            "Publication": "NA",
            "Expiration": "NA",
        }
    
    # CREA
    url = "https://airtable.com/v0.3/view/viwIRd51oyvWSBbVA/downloadCsv?x-time-zone=Europe%2FParis&x-user-locale=fr-FR&x-airtable-application-id=appDINCFyfK4thH9j&stringifiedObjectParams=%7B%22origin%22%3A%22viewMenuPopover%22%7D&requestId=reqRhui2A20V5Q54j&accessPolicy=%7B%22allowedActions%22%3A%5B%7B%22modelClassName%22%3A%22view%22%2C%22modelIdSelector%22%3A%22viwIRd51oyvWSBbVA%22%2C%22action%22%3A%22readSharedViewData%22%7D%2C%7B%22modelClassName%22%3A%22view%22%2C%22modelIdSelector%22%3A%22viwIRd51oyvWSBbVA%22%2C%22action%22%3A%22getMetadataForPrinting%22%7D%2C%7B%22modelClassName%22%3A%22view%22%2C%22modelIdSelector%22%3A%22viwIRd51oyvWSBbVA%22%2C%22action%22%3A%22readSignedAttachmentUrls%22%7D%2C%7B%22modelClassName%22%3A%22row%22%2C%22modelIdSelector%22%3A%22rows%20*%5BdisplayedInView%3DviwIRd51oyvWSBbVA%5D%22%2C%22action%22%3A%22createDocumentPreviewSession%22%7D%2C%7B%22modelClassName%22%3A%22view%22%2C%22modelIdSelector%22%3A%22viwIRd51oyvWSBbVA%22%2C%22action%22%3A%22downloadCsv%22%7D%2C%7B%22modelClassName%22%3A%22view%22%2C%22modelIdSelector%22%3A%22viwIRd51oyvWSBbVA%22%2C%22action%22%3A%22downloadICal%22%7D%2C%7B%22modelClassName%22%3A%22row%22%2C%22modelIdSelector%22%3A%22rows%20*%5BdisplayedInView%3DviwIRd51oyvWSBbVA%5D%22%2C%22action%22%3A%22downloadAttachment%22%7D%5D%2C%22shareId%22%3A%22shr5csVL9h62UjehO%22%2C%22applicationId%22%3A%22appDINCFyfK4thH9j%22%2C%22generationNumber%22%3A0%2C%22expires%22%3A%222025-11-06T00%3A00%3A00.000Z%22%2C%22signature%22%3A%22e974c130c5fab0afb190f2bb330ad86f5e70350546f77f98d10a08d589ab3efb%22%7D"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")

    soup_data = pd.read_csv(io.StringIO(str(soup)))
    for _, row in soup_data.iterrows():
        if row["Pourvu"] == "oui":
            continue

        job_count += 1
        jobs[f"SPE-{job_count}"] = {
            "Title": strip_accents(row["Mission"]),
            "Company": "CREA Mont-Blanc",
            "Type": "Job",
            "Location": strip_accents(f"Chamonix + {row["Lieu de travail (si plusieurs options, au choix)"]}"),
            "URL": "https://creamontblanc.org/fr/recrutement",
            "Publication": "NA",
            "Expiration": "NA",
        }

    # France Energies Marines
    url = "https://www.france-energies-marines.org/nous-rejoindre/"

    return pd.DataFrame.from_dict(jobs, orient='index')

def concours_alert():
    # CNRS : usually starts in June, show message if we are within 30 days.
    if (datetime.today()-datetime(datetime.today().year,6,1) < timedelta(days=30)):
        # stop showing it if out of date
        if not (datetime.today() > datetime(datetime.today().year,8,1)):
            print(f"{Bcolors.WARNING}ALERT : CNRS 'concours' starts soon!{Bcolors.ENDC}")
    
    # INRAE
    # several "concours", let's do them one by one
    url = "https://jobs.inrae.fr/concours"
    page = requests.get(url)
    soup = BeautifulSoup(page.content, "html.parser")

    for campaign in soup.find_all("div", class_="CampainTeaser"):
        # Don't show if out of date
        status = campaign.find("div", class_="CampainTeaser-highlight").span.get("class")[1].split("--")[1]
        if status == "close":
            continue
        
        concours_name = campaign.find("a").get_text().strip()
        starting_date = campaign.find("span", class_="CampainTeaser-date").get_text()
        print(f"{Bcolors.WARNING}ALERT : INRAE '{concours_name}' starts '{starting_date}'!{Bcolors.ENDC}")


if __name__ == "__main__":
    res = sfe_list("2025-10-03", verbose=True)