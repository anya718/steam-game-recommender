from recombee_api_client.api_requests import ListUserRatings
from config import get_client

client = get_client()

ratings = client.send(ListUserRatings("10008145"))

for rating in ratings:
    print(rating)
