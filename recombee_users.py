import pandas as pd
from recombee_api_client.api_requests import AddUser, Batch
from config import DB_NAME, get_client

PATH_DATASET = 'data/prepared/users_prepared.csv'


def send_users(client):
    df = pd.read_csv(PATH_DATASET, dtype={'user_id': 'string'})
    if 'user_id' not in df or df['user_id'].isna().any() or df['user_id'].duplicated().any():
        raise ValueError('Invalid or duplicate user_id')
    print(f'Se pregatesc {len(df)} utilizatori pentru {DB_NAME}...')
    requests = []

    for user_id in df['user_id']:
        requests.append(AddUser(str(user_id)))
        if len(requests) == 250:
            if client is not None:
                client.send(Batch(requests))
            requests = []

    if requests and client is not None:
        client.send(Batch(requests))

    if client is None:
        print(f'PREVIEW: would import {len(df)} user IDs. Sample: {df.user_id.head(3).tolist()}')
    else:
        print('Toti utilizatorii au fost trimisi!')


if __name__ == '__main__':
    client = get_client()
    send_users(client)
