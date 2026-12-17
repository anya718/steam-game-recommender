import pandas as pd
from recombee_api_client.api_requests import AddRating, Batch
from config import DB_NAME, get_client

PATH_DATASET = 'data/prepared/interactions_prepared.csv'


def load_interactions():
    df = pd.read_csv(PATH_DATASET, dtype={'user_id': 'string'})
    required = {'user_id', 'app_id', 'rating'}
    if not required.issubset(df.columns):
        raise ValueError(f'Columns missing: {required - set(df.columns)}')
    if df[['user_id', 'app_id']].isna().any().any() or df.duplicated(['user_id', 'app_id']).any():
        raise ValueError('Null or duplicate user-game interactions')
    if df['rating'].isna().any() or not set(df['rating'].unique()).issubset({-1, 1}):
        raise ValueError('Only +1 and -1 ratings allowed')

    game_ids = set(pd.read_csv('data/prepared/games_prepared.csv', usecols=['app_id'])['app_id'].astype(str))
    user_ids = set(pd.read_csv('data/prepared/users_prepared.csv', usecols=['user_id'], dtype='string')['user_id'].astype(str))
    if not set(df['app_id'].astype(str)).issubset(game_ids):
        raise ValueError('Some reviews refer to games outside games_prepared.csv')
    if not set(df['user_id'].astype(str)).issubset(user_ids):
        raise ValueError('Some reviews refer to users outside users_prepared.csv')
    print(f'S-au incarcat {len(df)} ratinguri reale din dataset.')
    return df


def send_ratings(client, df):
    requests = []
    print(f'Se pregatesc {len(df)} interactiuni AddRating pentru {DB_NAME}...')

    for index, row in df.iterrows():
        options = {'cascade_create': False}
        if 'date' in df.columns and pd.notna(row['date']):
            timestamp = pd.to_datetime(row['date'], errors='coerce', utc=True)
            if pd.notna(timestamp):
                options['timestamp'] = timestamp.isoformat().replace('+00:00', 'Z')
        requests.append(AddRating(str(row['user_id']), str(int(row['app_id'])), int(row['rating']), **options))

        if len(requests) == 250:
            if client is not None:
                client.send(Batch(requests))
                print(f'S-au trimis {index + 1} interactiuni...')
            requests = []

    if requests and client is not None:
        client.send(Batch(requests))

    if client is None:
        print(f'PREVIEW: would import {len(df)} ratings.')
        print(f"Positive: {(df['rating'] == 1).sum()}; negative: {(df['rating'] == -1).sum()}")
        print(df[['user_id', 'app_id', 'rating']].head(3).to_string(index=False))
    else:
        print('Toate interactiunile au fost trimise!')


if __name__ == '__main__':
    client = get_client()
    interactions = load_interactions()
    send_ratings(client, interactions)
