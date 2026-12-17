import pandas as pd
from recombee_api_client.api_requests import AddItemProperty, ListItemProperties
from recombee_api_client.exceptions import APIException
from config import DB_NAME, get_client

PATH_DATASET = 'data/prepared/games_prepared.csv'
PROPRIETATI_CATALOG = [
    {'name': 'title', 'type': 'string'},
    {'name': 'date_release', 'type': 'timestamp'},
    {'name': 'price_final', 'type': 'double'},
    {'name': 'positive_ratio', 'type': 'double'},
    {'name': 'user_reviews', 'type': 'int'},
    {'name': 'win', 'type': 'boolean'},
    {'name': 'mac', 'type': 'boolean'},
    {'name': 'linux', 'type': 'boolean'},
    {'name': 'rating', 'type': 'string'},
    {'name': 'description', 'type': 'string'},
    {'name': 'tags', 'type': 'set'},
]


def load_dataset():
    df = pd.read_csv(PATH_DATASET)
    print(f'Dataset incarcat cu succes! Total randuri: {len(df)}')
    
    print('\nPreview primele 3 randuri:')
    print(df.head(3).to_string(index=False))
    return df


def set_properties(client):
    print(f'\nSe definesc proprietatile pentru {DB_NAME}...')
    for prop in PROPRIETATI_CATALOG:
        try:
            client.send(AddItemProperty(prop['name'], prop['type']))
            print(f"Proprietatea '{prop['name']}' ({prop['type']}) a fost adaugata.")
        except APIException as e:
            if 'already exists' in str(e).lower():
                print(f"Proprietatea '{prop['name']}' exista deja.")
            else:
                print(f"Eroare API la proprietatea '{prop['name']}': {e}")


def verify(client):
    print('\nProprietatile configurate in Recombee:')
    for prop in client.send(ListItemProperties()):
        print(f"- {prop['name']} => {prop['type']}")


if __name__ == '__main__':
    client = get_client()
    df = load_dataset()

    present = [prop for prop in PROPRIETATI_CATALOG if prop['name'] in df.columns]
    if len(present) != len(PROPRIETATI_CATALOG):
        missing = [p['name'] for p in PROPRIETATI_CATALOG if p['name'] not in df.columns]
        raise ValueError(f'Missing expected item columns: {missing}')
    if client is None:
        print(f'\nWould create/verify these item properties in {DB_NAME}:')
        for prop in present:
            print(f"- {prop['name']} ({prop['type']})")
    else:
        set_properties(client)
        verify(client)
