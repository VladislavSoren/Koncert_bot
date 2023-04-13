import logging
import time

import parser_CCM
import parser_vladimirkoncert
import parser_bar_zeh


while True:

    website_all_events = 'https://vgso.ru/?menu=concert&group=704'
    base_site_path = 'https://vgso.ru'

    print('Start_parsing_CCM')
    logging.info(f"Start_parsing_CCM")
    inf_dict = parser_CCM.get_inf_all_events(website_all_events, base_site_path, 'events_ccm')
    # stop_process = None
    logging.info(f"Number of event in baze : {len(inf_dict)}")
    print('Stop_parsing_CCM')
    logging.info(f"Stop_parsing_CCM")
    time.sleep(10)



    website_all_events = 'https://vladimirkoncert.ru/shows'
    base_site_path = 'https://vladimirkoncert.ru'

    print('Start_parsing_Vladimir')
    parser_vladimirkoncert.get_inf_expected_and_afish(base_site_path, 'expected_events_vladimir', 'afish_events_vladimir')
    # stop_process = None
    logging.info(f"Parser before get_inf_all_events")
    inf_dict = parser_vladimirkoncert.get_inf_all_events(website_all_events, base_site_path, 'events_vladimir')
    print('Stop_parsing_Vladimir')
    time.sleep(10)



    website_all_events = 'https://xn----7sbcs7c6af.xn--p1ai/'
    base_site_path = 'https://xn----7sbcs7c6af.xn--p1ai/'

    stop_process = None
    #  stop_process 'stop_all'
    print('Start_parsing_bar_zeh')
    logging.info(f"Start_parsing_bar_zeh")
    inf_dict = parser_bar_zeh.get_inf_all_events(website_all_events, 'events_bar_zeh')
    print('Stop_parsing_bar_zeh')
    logging.info(f"Stop_parsing_bar_zeh")