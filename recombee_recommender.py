import math

import pandas as pd
from recombee_api_client.api_requests import RecommendItemsToItem, RecommendItemsToUser

from config import get_client

GAMES_FILE = 'data/prepared/games_prepared.csv'


def recommend_popular(count=5):
    """Rank games by Steam review volume and positive review percentage (no API call)."""
    games = pd.read_csv(GAMES_FILE)
    games['user_reviews'] = pd.to_numeric(games['user_reviews'], errors='coerce').fillna(0).clip(lower=0)
    games['positive_ratio'] = pd.to_numeric(games['positive_ratio'], errors='coerce').fillna(0).clip(0, 100)

    # Review count matters, while the logarithm prevents huge games from overwhelming the ranking.
    games['score'] = games['positive_ratio'] * games['user_reviews'].map(math.log1p)
    games = games.sort_values(['score', 'user_reviews', 'app_id'], ascending=[False, False, True])

    return [
        {
            'id': str(int(row['app_id'])),
            'title': str(row['title']),
            'price_final': None if pd.isna(row.get('price_final')) else float(row['price_final']),
            'rating': None if pd.isna(row.get('rating')) else str(row['rating']),
            'positive_ratio': float(row['positive_ratio']),
            'user_reviews': int(row['user_reviews']),
        }
        for _, row in games.head(count).iterrows()
    ]


def _get_recommendations(response):
    """Use the same result format for both Recombee recommendation endpoints."""
    return [
        {'id': item['id'], **item.get('values', {})}
        for item in response['recomms']
    ]


def recommend_similar(client, game_id, count=5):
    """Return items similar to game_id using Recombee's model."""
    response = client.send(
        RecommendItemsToItem(
            str(game_id), None, count,
            logic='recombee:similar',
            return_properties=True,
        )
    )
    return _get_recommendations(response)


def recommend_personal(client, user_id, count=5):
    """Recommend games based on the user's existing +1/-1 ratings in Recombee."""
    response = client.send(
        RecommendItemsToUser(
            str(user_id), count,
            logic='recombee:personal',
            return_properties=True,
            cascade_create=False,
        )
    )
    return _get_recommendations(response)


def show_games(games):
    if not games:
        print('No recommendations returned.')
    for i, game in enumerate(games, 1):
        print(f"{i}. {game.get('title') or game['id']} (ID: {game['id']})")


if __name__ == '__main__':
    print('\nPOPULAR GAMES (local ranking)')
    show_games(recommend_popular())

    # Test
    game_id = '225300'
    user_id = '10049629'
    client = get_client()

    print(f'\nSIMILAR TO GAME {game_id}')
    show_games(recommend_similar(client, game_id))

    print(f'\nPERSONALIZED FOR USER {user_id}')
    show_games(recommend_personal(client, user_id))
