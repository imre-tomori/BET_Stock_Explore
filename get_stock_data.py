#from selenium import webdriver
#from selenium.webdriver.common.keys import Keys
#from selenium.webdriver.support import expected_conditions as EC

from datetime import datetime, timedelta
from time import sleep
import os
import config
import yfinance as yf


def close_pop_up():

    cookie_banner = driver.find_element_by_id("cookie-warn")
    cookie_button = cookie_banner.find_element_by_tag_name("button")
    ticker_banner = driver.find_element_by_id("ticker")
    ticker_button = ticker_banner.find_element_by_xpath("//div[@class='ticker-show-hide hover-wrap-parent icon-eye-minus']")

    cookie_button.click()
    ticker_button.click()


def adatletoltes_section(idoszakos_bontas_value, start_date_formatted, end_date_formatted, adatforma_value, adattipus_value):
    
    # időszakos bontás
    
    idoszakos_bontas = driver.find_element_by_id("select2-instrumentResolutionInput-container")
    idoszakos_bontas.click()
    idoszakos_bontas_category = driver.find_element_by_xpath("//ul[@id='select2-instrumentResolutionInput-results']//li[contains(., '" + idoszakos_bontas_value + "')]")
    idoszakos_bontas_category.click()
    
    # Dátum
    
    naptol_napig_start = driver.find_element_by_id("instrumentStartingDate")
    naptol_napig_start.clear()
    naptol_napig_start.send_keys(start_date_formatted)

    naptol_napig_end = driver.find_element_by_id("instrumentEndingDate")
    naptol_napig_end.clear()
    naptol_napig_end.send_keys(end_date_formatted)

    # Adatforma

    adatforma = driver.find_element_by_id("select2-dataFormatInput-container")
    adatforma.click()
    adatforma_category = driver.find_element_by_xpath("//ul[@id='select2-dataFormatInput-results']//li[contains(., '" + adatforma_value + "')]")
    adatforma_category.click()

    # Adattípus

    adattipus = driver.find_element_by_id("select2-dataTypeInput-container")
    adattipus.click()
    adattipus_category = driver.find_element_by_xpath("//ul[@id='select2-dataTypeInput-results']//li[contains(., '" + adattipus_value + "')]")
    adattipus_category.click()


def fill_sections(security_category, first, BET_parameter):
    
    # Indicator check to only open up accordion once
    
    if first:

        # Open up accordion

        accordion_banner = driver.find_element_by_id(BET_parameter[0])
        accordion_banner.click()
    
    # Click "Kategória" drop down

    section = driver.find_element_by_id(BET_parameter[1])
    section.click()
    
    # Select the specific category

    section_category = driver.find_element_by_xpath("//ul[@id='" + BET_parameter[2] + "']//li[contains(.,'" + security_category + "')]")
    section_category.click()
    
    active_elem = driver.switch_to.active_element
    active_elem.send_keys(Keys.ESCAPE)
    
    section_button = driver.find_element_by_id(BET_parameter[3])
    section_button.click()


def get_BET_data(start_date = config.start_date, end_date = config.end_date, security_categories = config.security_categories, delete_current = True):
    
    # Clear out download directory
    stock_data_path = os.getcwd() + config.PATH_BET
    if delete_current:
        [os.remove(stock_data_path+'\\'+stock_file) for stock_file in os.listdir(stock_data_path)]
    
    # Set up firefox profile to auto download the files

    profile = webdriver.FirefoxProfile()
    profile.set_preference("browser.download.folderList", 2)
    profile.set_preference("browser.download.manager.showWhenStarting", False)
    profile.set_preference("browser.download.dir", stock_data_path)
    profile.set_preference("browser.helperApps.alwaysAsk.force", False)
    profile.set_preference("browser.helperApps.neverAsk.saveToDisk", "text/csv;application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;charset=UTF-8")
    profile.update_preferences()

    ## Initialize driver
    global driver
    driver = webdriver.Firefox(firefox_profile=profile)

    try:
        driver.get('https://www.bet.hu/oldalak/adatletoltes')
    except:
        print ("Invalid URL")

    ## Call functions

    # Remove cookie and ticker banner to not obscure other tags.
    close_pop_up()

    # Fill out "Adatletöltés" dropdown section
    adatletoltes_section('Naptól napig', start_date, end_date, 'Vesszővel elválasztott (.csv)', 'Részletes (értékek, átlagok, forgalom)')

    # Fill out all sections
    
    for security_type in security_categories.keys():
        first = True
        for security_category in security_categories[security_type]:    
        
            fill_sections(security_category, first, config.BET_parameters[security_type])
            
            if security_category == 'Turbo Certifikát és Warrant':
                sleep(30)
            else:
                sleep(3)
            first = False
        
    driver.close()
    
    return str(len(os.listdir(stock_data_path)))+'/'+str(sum(len(x) for x in security_categories.values()))+ ' files downloaded.'


def get_XETRA_data(period = '1y', interval = '1d', tickers = config.xetra_ticker_list, delete_current = False):
    
    # Clear out download directory
    stock_data_path = os.getcwd() + config.PATH_XETRA
    if delete_current:
        [os.remove(stock_data_path+'\\'+stock_file) for stock_file in os.listdir(stock_data_path)]
    
    batch_size = 100
    tickers_split = [tickers[i:i + batch_size] for i in range(0, len(tickers), batch_size)]

    print(f"Batch size: {len(tickers_split)}", end="\n")

    for idx, tickers in enumerate(tickers_split):
        stock_data = yf.download(tickers = tickers, period = period, interval = interval, group_by = 'column')

        filename = f"{stock_data_path}XETRA_close_{idx+1}.csv"
        stock_data['Close'].to_csv(filename)
        print(f"Batch {idx+1} saved.", end="\n")

    print(f"All batches downloaded.", end="\n")

def get_stock_data (source, delete_current):

    if source == 'BET':
        ## Declare variables

        # Max date range is 6 years
        end_date = datetime.today() - timedelta(days=1)
        start_date = end_date - timedelta(days=2*365)
        end_date_formatted, start_date_formatted = end_date.strftime("%Y.%m.%d."), start_date.strftime("%Y.%m.%d.")
    
        # Download stock data
    
        message = get_BET_data(start_date_formatted, end_date_formatted, security_categories = config.security_categories)
        print(message)

    elif source == 'XETRA':

        get_XETRA_data(period = '1y', interval = '1d', tickers = config.xetra_ticker_list, delete_current = delete_current)


### Main

if __name__ == "__main__":
    
    ## Declare variables

    # Max date range is 6 years
    end_date = datetime.today() - timedelta(days=1)
    start_date = end_date - timedelta(days=2*365)
    end_date_formatted, start_date_formatted = end_date.strftime("%Y.%m.%d."), start_date.strftime("%Y.%m.%d.")
    
    # Download stock data
    
    message = get_BET_data(start_date_formatted, end_date_formatted, security_categories = config.security_categories)
    print(message)

