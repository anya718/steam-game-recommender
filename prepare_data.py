from collections import Counter
from pathlib import Path
import hashlib
import json
import re

import pandas as pd

RAW = Path('data/raw')
OUT = Path('data/prepared')
GAME_COUNT = 2500
MIN_REVIEWS = 10
SEED = 42
CHUNK_SIZE = 500_000

EXCLUDE_TITLES = re.compile(
    r"\b("
    r"DLC|Soundtrack|OST|Expansion|Season Pass|"
    r"Artbook|Art Book|Wallpapers?|"
    r"Bonus Content|Cosmetic Pack|Supporter Pack|"
    r"Upgrade Pack|Content Pack|Demo"
    r")\b",
    re.IGNORECASE
)


def load_metadata():
    metadata = []

    with open(RAW / 'games_metadata.json', encoding='utf-8') as file:
        for line in file:
            if line.strip():
                metadata.append(json.loads(line))

    return pd.DataFrame(metadata)[['app_id', 'description', 'tags']]

def select_games():
    games = pd.read_csv(RAW / 'games.csv', low_memory=False)
    games['app_id'] = pd.to_numeric(games['app_id'], errors='coerce')
    games['user_reviews'] = pd.to_numeric(games['user_reviews'], errors='coerce').fillna(0)
    games = games.dropna(subset=['app_id', 'title']).drop_duplicates('app_id').copy()
    games['app_id'] = games['app_id'].astype('int64')

    # Exclude likely DLCs, soundtracks and other non-base-game products.
    excluded = games['title'].str.contains(EXCLUDE_TITLES, na=False)
    print(f'Excluded {excluded.sum()} games by title')
    games = games[~excluded].copy()

    # Same percentile groups and sample proportions as the original script.
    rank = games['user_reviews'].rank(pct=True, method='first')
    games['tier'] = 'mid'
    games.loc[rank <= .30, 'tier'] = 'less_reviewed'
    games.loc[rank > .80, 'tier'] = 'popular'

    count = min(GAME_COUNT, len(games))
    quotas = {'popular': round(.30 * count), 'mid': round(.50 * count)}
    quotas['less_reviewed'] = count - sum(quotas.values())
    selected = pd.concat([
        games[games['tier'] == tier].sample(
            n=min(n, (games['tier'] == tier).sum()), random_state=SEED
        )
        for tier, n in quotas.items() if n
    ])
    if len(selected) < count:
        pool = games[~games['app_id'].isin(selected['app_id'])]
        selected = pd.concat([
            selected, pool.sample(n=count - len(selected), random_state=SEED)
        ])
    selected = selected.merge(
        load_metadata(),
        on='app_id',
        how='left'
    )

    selected['description'] = selected['description'].fillna('')

    # Store lists as JSON strings in the CSV.
    selected['tags'] = selected['tags'].apply(
        lambda x: json.dumps(x) if isinstance(x, list) else '[]'
    )

    print(f"Games with descriptions: {(selected['description'] != '').sum()}")
    print(f"Games with tags: {(selected['tags'] != '[]').sum()}")

    return selected.sort_values('app_id').reset_index(drop=True)


def review_chunks(columns):
    return pd.read_csv(
        RAW / 'recommendations.csv', usecols=columns,
        dtype={'app_id': 'Int64', 'user_id': 'string'},
        chunksize=CHUNK_SIZE, low_memory=False
    )


def prepare_reviews(game_ids):
    header = pd.read_csv(RAW / 'recommendations.csv', nrows=0).columns
    columns = [c for c in ('app_id', 'user_id', 'is_recommended',
                           'date', 'hours', 'review_id', 'helpful', 'funny') if c in header]
    required = {'app_id', 'user_id', 'is_recommended'}
    if not required.issubset(columns):
        raise ValueError(f'Missing review columns: {required - set(columns)}')

    def clean(chunk):
        chunk = chunk[chunk['app_id'].isin(game_ids)].dropna(subset=['user_id']).copy()
        chunk['user_id'] = chunk['user_id'].str.strip()
        chunk = chunk[chunk['user_id'].ne('')]
        flags = chunk['is_recommended'].astype('string').str.lower().str.strip()
        return chunk[flags.isin(('true', 'false', '1', '0'))]

    # Pass 1: count reviews per user among selected games.
    counts = Counter()
    for chunk in review_chunks(columns):
        counts.update(clean(chunk)['user_id'].value_counts().to_dict())
    candidate_users = {u for u, n in counts.items() if n >= MIN_REVIEWS}
    print(f'Users with {MIN_REVIEWS}+ review rows: {len(candidate_users):,}')

    # Pass 2: collect only eligible users (small enough to fit in memory).
    parts = []
    for chunk in review_chunks(columns):
        filtered = clean(chunk)
        filtered = filtered[filtered['user_id'].isin(candidate_users)]
        if not filtered.empty:
            parts.append(filtered)
    if not parts:
        raise ValueError('No matching reviews: adjust the selection or threshold')
    reviews = pd.concat(parts, ignore_index=True)
    before = len(reviews)

    # Keep the latest review per (user, game), or the last CSV row if no date.
    if 'date' in reviews:
        reviews['_date'] = pd.to_datetime(reviews['date'], errors='coerce', utc=True)
        reviews = reviews.sort_values('_date', kind='stable', na_position='first')
    reviews = reviews.drop_duplicates(['user_id', 'app_id'], keep='last')
    reviews = reviews.drop(columns=['_date'], errors='ignore')
    duplicates = before - len(reviews)

    # Apply the threshold again, now based on DISTINCT reviewed games.
    reviews_per_user = reviews.groupby('user_id')['app_id'].nunique()
    valid_users = reviews_per_user[reviews_per_user >= MIN_REVIEWS].index
    reviews = reviews[reviews['user_id'].isin(valid_users)].copy()
    reviews['app_id'] = reviews['app_id'].astype('int64')
    reviews['rating'] = reviews['is_recommended'].astype('string').str.lower().map(
        {'true': 1, '1': 1, 'false': -1, '0': -1}
    ).astype('int8')
    reviews = reviews.sort_values(['user_id', 'app_id']).reset_index(drop=True)
    return reviews, duplicates


def main():
    games = select_games()
    reviews, duplicates = prepare_reviews(set(games['app_id']))
    users = pd.DataFrame({'user_id': sorted(reviews['user_id'].unique())})
    games['selected_review_count'] = games['app_id'].map(
        reviews['app_id'].value_counts()
    ).fillna(0).astype(int)

    OUT.mkdir(parents=True, exist_ok=True)
    files = {
        'games_prepared.csv': games,
        'users_prepared.csv': users,
        'interactions_prepared.csv': reviews,
    }
    for name, df in files.items():
        df.to_csv(OUT / name, index=False)

    report = {
        'settings': {'games': GAME_COUNT, 'min_user_reviews': MIN_REVIEWS, 'seed': SEED},
        'games': len(games), 'users': len(users), 'interactions': len(reviews),
        'duplicates_removed': duplicates,
        'games_with_reviews': int((games['selected_review_count'] > 0).sum()),
        'positive': int((reviews['rating'] == 1).sum()),
        'negative': int((reviews['rating'] == -1).sum()),
        'sha256': {name: hashlib.sha256((OUT / name).read_bytes()).hexdigest()
                   for name in files},
    }
    (OUT / 'preparation_report.json').write_text(json.dumps(report, indent=2))

    print('\nFINAL DATASET (no Recombee API calls)')
    for key in ('games', 'users', 'interactions', 'duplicates_removed',
                'games_with_reviews', 'positive', 'negative'):
        print(f'{key}: {report[key]:,}')
    print('\nInteractions by tier:')
    print(games.groupby('tier')['selected_review_count'].agg(['count', 'sum']))
    print(f'\nSaved to {OUT}/')


if __name__ == '__main__':
    main()
