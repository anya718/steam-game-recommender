import pandas as pd
from recombee_api_client.api_requests import SetItemValues, Batch
from config import DB_NAME, get_client
import json

PATH_DATASET = 'data/prepared/games_prepared.csv'


def send_items(client):
    df = pd.read_csv(PATH_DATASET)
    if df['app_id'].isna().any() or df['app_id'].duplicated().any():
        raise ValueError('Invalid or duplicate app_id')
    print(f'Se pregatesc {len(df)} jocuri pentru {DB_NAME}...')

    requests = []
    for index, row in df.iterrows():
        item_id = str(int(row['app_id']))
        properties = {
            'title': str(row['title']),
            'date_release': pd.to_datetime(row['date_release'], errors='coerce', utc=True),
            'price_final': row['price_final'],
            'positive_ratio': row['positive_ratio'],
            'user_reviews': row['user_reviews'],
            'win': row['win'],
            'mac': row['mac'],
            'linux': row['linux'],
            'rating': row['rating'],
            'description': row['description'],
            'tags': row['tags'],
        }

        # Convertim valorile in tipuri acceptate de Recombee.
        for name in ('price_final', 'positive_ratio'):
            properties[name] = None if pd.isna(properties[name]) else float(properties[name])
        properties['user_reviews'] = None if pd.isna(properties['user_reviews']) else int(properties['user_reviews'])
        for name in ('win', 'mac', 'linux'):
            value = properties[name]
            if pd.isna(value):
                properties[name] = None
            elif isinstance(value, str):
                if value.strip().lower() not in ('true', 'false', '1', '0'):
                    raise ValueError(f'Bad boolean {name}={value!r} in app_id={item_id}')
                properties[name] = value.strip().lower() in ('true', '1')
            else:
                properties[name] = bool(value)
        release = properties['date_release']
        properties['date_release'] = None if pd.isna(release) else release.isoformat().replace('+00:00', 'Z')
        properties['rating'] = (
            None if pd.isna(properties['rating'])
            else str(properties['rating'])
        )

        properties['description'] = (
            '' if pd.isna(properties['description'])
            else str(properties['description'])
        )

        properties['tags'] = (
            json.loads(properties['tags'])
            if pd.notna(properties['tags'])
            else []
        )

        requests.append(SetItemValues(item_id, properties, cascade_create=True))

        if len(requests) == 250:
            if client is not None:
                client.send(Batch(requests))
            requests = []
            if client is not None:
                print(f'S-au trimis {index + 1} jocuri...')

    if requests and client is not None:
        client.send(Batch(requests))

    if client is None:
        print(f'PREVIEW: would import {len(df)} games. Sample:')
        print(df[['app_id', 'title']].head(3).to_string(index=False))
    else:
        print('Toate jocurile au fost trimise!')


if __name__ == '__main__':
    client = get_client()
    send_items(client)
