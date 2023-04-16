from time import strftime, localtime
import os
from dotenv import load_dotenv, find_dotenv

import vk_api
import re

import datetime

import warnings
warnings.filterwarnings('ignore')


# Функция получения глобальных данных по посту
def get_global_post_inf(post):
    geo_here = False

    # ......Глобальные данные (всего поста)......
    if 'geo' in post.keys():
        geo_here = True
        geo_data = post['geo']
        geo_coordinates = geo_data['coordinates']
        geo_title = geo_data['place']['title']
        geo_country = geo_data['place']['country']
        geo_city = geo_data['place']['city']

    likes_data = post['likes']
    likes_count = likes_data['count']
    likes_user_likes = likes_data['user_likes']

    reposts_data = post['reposts']
    reposts_count = reposts_data['count']
    reposts_user_reposted = reposts_data['user_reposted']

    if 'views' in post:
        views_data = post['views']
        views_count = views_data['count']
    else:
        views_data = 0
        views_count = 0

    text_data = post['text']

    if geo_here:
        all_global_inf = [geo_here, geo_coordinates, geo_title, geo_country, geo_city, likes_count, likes_user_likes,
                          reposts_count, views_count, text_data]
    else:
        all_global_inf = [geo_here, likes_count, likes_user_likes,
                          reposts_count, views_count, text_data]

    return all_global_inf


# Функция получения словаря типа {content_type : content}
def get_attachments_dict(post_attachments):

    attachments_dict = {}

    for index, post_attachment in enumerate(post_attachments):

        # Блок парсинга фото
        if post_attachment['type'] == 'photo':
            post_attachment_photo = post_attachment['photo']

            attachments_dict[f'photo_text_{index}'] = post_attachment_photo['text']

            for size_dict in post_attachment_photo['sizes']:
                if (size_dict['height'] > 300) and (size_dict['height'] < 700):
                    attachments_dict[f'photo_url_{index}'] = size_dict['url']
                    break

        # Блок парсинга видео
        if post_attachment['type'] == 'video':
            post_attachment_video = post_attachment['video']
            attachments_dict[f'video_title_{index}'] = post_attachment_video['title']
            if 'description' in post_attachment_video.keys():
                attachments_dict[f'video_description_{index}'] = post_attachment_video['description']
            # video_content_restricted_message = post_attachment_video['content_restricted_message']

        # Блок парсинга ссылки
        if post_attachment['type'] == 'link':
            post_attachment_link = post_attachment['link']
            attachments_dict[f'link_title_{index}'] = post_attachment_link['title']
            attachments_dict[f'link_description_{index}'] = post_attachment_link['description']
            attachments_dict[f'link_url_{index}'] = post_attachment_link['url']


        # https://vk.com/public218902339?z=album161830022_291415214
        # https://vk.com/4brewers?z=album-44874682_286435025

        # Блок парсинга альбома
        if post_attachment['type'] == 'album':
            post_attachment_album = post_attachment['album']
            attachments_dict[f'album_title_{index}'] = post_attachment_album['title']
            attachments_dict[f'album_description_{index}'] = post_attachment_album['description']

            for size_dict in post_attachment_album['thumb']['sizes']:
                if (size_dict['height'] > 300) and (size_dict['height'] < 700):
                    attachments_dict[f'album_url_{index}'] = size_dict['url']
                    break
            pass


        # Блок парсинга документа
        if post_attachment['type'] == 'doc':
            post_attachment_doc = post_attachment['doc']
            attachments_dict[f'doc_title_{index}'] = post_attachment_doc['title']
            attachments_dict[f'doc_url_{index}'] = post_attachment_doc['url']

        # Блок парсинга аудио
        if post_attachment['type'] == 'audio':
            # post_attachment_audio = post_attachment['audio']
            # attachments_dict[f'audio_artist_{index}'] = post_attachment_audio['artist']
            # attachments_dict[f'audio_title_{index}'] = post_attachment_audio['title']
            pass

        # Блок парсинга опроса
        if post_attachment['type'] == 'poll':
            pass

    return attachments_dict

def get_posts_inf(POSTS_COUNT=5):
    # Конфиденциальные данные
    load_dotenv(find_dotenv()) # погрузка .env
    API_TOKEN = os.getenv('VK_TOKEN')



    # ID_VK_MY = 161830022
    ID_VK_MY_GROUP = -218902339

    # создание сессии
    vk_session = vk_api.VkApi(token=API_TOKEN)
    api = vk_session.get_api()

    posts_list = api.wall.get(owner_id=ID_VK_MY_GROUP, count=POSTS_COUNT)
    posts_list = posts_list['items']

    posts_info_list = []

    for post in posts_list:

        # Если это пересланный пост
        if 'copy_history' in post.keys():
            copy_history = True
            # Разрываем attachments

            post_attachments = post['copy_history'][0]['attachments']
            attachments_dict = get_attachments_dict(post_attachments)

            all_global_inf = get_global_post_inf(post)
            # attachments_dict['global_text'] = all_global_inf[-1]
            attachments_dict['global_text'] = all_global_inf[-1] = post['copy_history'][0]['text']

        # Если это собственный пост группы
        else:

            post_attachments = post['attachments']
            attachments_dict = get_attachments_dict(post_attachments)

            all_global_inf = get_global_post_inf(post)
            attachments_dict['global_text'] = all_global_inf[-1]


            # Функция получения хэштэга из текста поста
            def give_hashtag_if_exist(post_text):
                hashtags_list = ['#концерт', '#вечеринка', '#неформат']

                for hashtag in hashtags_list:
                    if hashtag in post_text:
                        return hashtag
                return None

            hashtag = give_hashtag_if_exist(attachments_dict['global_text'])


            year = strftime('%Y', localtime(posts_list[0]['date']))
            attachments_dict['year'] = year

            pattern = r'\d{2}\.\d{2}'
            date_day_mon = re.findall(pattern, attachments_dict['global_text'])[0]
            date_day_mon_year = f'{date_day_mon}.{year}'
            dates_year_mon_day = str(datetime.datetime.strptime(date_day_mon_year, '%d.%m.%Y').date())
            attachments_dict['dates_year_mon_day'] = dates_year_mon_day

            pattern = r'\d{2}\:\d{2}'
            times_events = re.findall(pattern, attachments_dict['global_text'])[0]
            attachments_dict['times_events'] = times_events

            names = attachments_dict['global_text'].split(times_events)[1].split('\n')[0].strip()
            attachments_dict['names'] = names

            attachments_dict['places'] = 'КБ ЦЕХ'

            attachments_dict['descriptions'] = attachments_dict['global_text']

            attachments_dict['urls_images'] = attachments_dict['photo_url_0']

            attachments_dict['urls_payments'] = attachments_dict['global_text'].split('Билеты по ссылке:')[1].strip()

            attachments_dict['indexes_events_on_site'] = posts_list[0]['id']

    # '%Y-%m-%d'

        posts_info_list.append(attachments_dict)

    return posts_info_list


get_posts_inf(POSTS_COUNT=1)