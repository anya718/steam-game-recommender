import argparse
import os
from recombee_api_client.api_client import RecombeeClient, Region

DB_NAME = 'anya-prod'
REGION = Region.EU_WEST


def get_client():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview', action='store_true', help='Show what would be imported; do not connect')
    args = parser.parse_args()

    if args.preview:
        print(f'PREVIEW ONLY: no changes to {DB_NAME}')
        return None

    token = os.getenv('RECOMBEE_PRIVATE_TOKEN')
    if not token:
        parser.error('Set RECOMBEE_PRIVATE_TOKEN before importing.')
    return RecombeeClient(DB_NAME, token, region=REGION)
