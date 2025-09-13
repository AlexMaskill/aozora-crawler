import requests
from bs4 import BeautifulSoup
import os
import json
import time
import logging

URL = "https://www.aozora.gr.jp/index_pages/person_all.html"
SLEEP_INTERVAL = 0.05  # seconds

logging.basicConfig(level=logging.INFO)

def fetch_author_data(session, author_url):
    try:
        response = session.get(author_url)
        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.content, 'html.parser')
        authorInfoTable = soup.find('table', summary='作家データ')
        authorData = {}
        if authorInfoTable:
            rows = authorInfoTable.find_all('tr')[:3]
            for row in rows:
                cols = row.find_all('td')
                if len(cols) == 2:
                    key = cols[0].get_text(strip=True)
                    value = cols[1].get_text(strip=True)
                    authorData[key] = value
            worksEntries = soup.find('ol')
            worksData = fetch_works_data(session, worksEntries) if worksEntries else {}
            authorData["Works"] = worksData
        return authorData
    except Exception as e:
        logging.exception(f"Error fetching author data from {author_url}: {e}")
        return {}

def fetch_works_data(session, worksEntries):
    worksData = {}
    worksCount = len(worksEntries.find_all('li')) if worksEntries else 0
    count = 0
    worksData['WorksCount'] = worksCount
    if not worksEntries:
        return worksData
    for work in worksEntries.find_all('li'):#[:5]:  # Limit to first 5 works for testing
        workData = {}
        workLink = work.find('a')
        if workLink and 'href' in workLink.attrs:
            try:
                workResponse = session.get("https://www.aozora.gr.jp/" + workLink['href'][2:])
                time.sleep(SLEEP_INTERVAL)  # Be polite and avoid overwhelming the server
                workResponse.encoding = workResponse.apparent_encoding
                workSoup = BeautifulSoup(workResponse.content, 'html.parser')
                titleData = workSoup.find("table", summary="タイトルデータ")
                titleTag = titleData.find('font', size="+2") if titleData else None
                if titleTag:
                    workData['Title'] = titleTag.get_text(strip=True)
                htmlLinkTable = workSoup.find("table", summary="ダウンロードデータ")
                if htmlLinkTable:
                    htmlLinks = htmlLinkTable.find_all("tr")
                    htmlLink = htmlLinks[-1].find('a')
                    if htmlLink and 'href' in htmlLink.attrs:
                        workData['HTMLLink'] = htmlLink['href']
            except Exception as e:
                logging.exception(f"Error fetching work data from {workLink['href']}: {e}")
        worksData[workData.get('Title', 'Unknown')] = workData
        count += 1
        if count % 10 == 0:
            logging.info(f"Processed {count} works of an expected total of {worksCount}...")
    return worksData

# Iterate through all authors and retrieve:
# Their Name
# The kana reading of their name
# Their Name in English
# Their Birth and Death Years
# The Number Of Works
# Information based on all works catalogued on Aozora
# Store this information in a JSON file
def fetch_authors():
    authorCatalogue = {}
    count = 0
    with requests.Session() as session:
        response = session.get(URL)
        response.encoding = response.apparent_encoding
        soup = BeautifulSoup(response.content, 'html.parser')
        authorSections = soup.find_all('ol')
        for authorSection in authorSections:  # Limit to first 2 sections for testing
            authors = authorSection.find_all('li')
            for author in authors:#[:10]:  # Limit to first 10 authors for testing
                authorLink = author.find('a')
                if not authorLink or 'href' not in authorLink.attrs:
                    continue
                authorUrl = "https://www.aozora.gr.jp/index_pages/" + authorLink['href']
                authorData = fetch_author_data(session, authorUrl)
                authorCatalogue[authorData.get('作家名：', 'Unknown')] = authorData
                count += 1
                if count % 10 == 0:
                    logging.info(f"Processed {count} authors...")
                time.sleep(SLEEP_INTERVAL)  # Be polite and avoid overwhelming the server
    
    results_path = os.path.join(os.path.dirname(__file__), "results.txt")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(authorCatalogue, f, ensure_ascii=False, indent=2)  # Initialize with an empty list

if __name__ == "__main__":
    fetch_authors()