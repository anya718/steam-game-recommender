# Steam Game Recommender

## Dataset

Source: https://www.kaggle.com/datasets/antonkozyriev/game-recommendations-on-steam

Run `prepare_data.py` to generate:

- `data/prepared/games_prepared.csv` (2,500 games)
- `data/prepared/users_prepared.csv` (5,412 users)
- `data/prepared/interactions_prepared.csv` (88,906 ratings)

Command: python prepare_data.py

## Setup

Install: `pip install -r requirements.txt`

Set private token in terminal:

```powershell
$env:RECOMBEE_PRIVATE_TOKEN = "token"
```

## Preview

```bash
python recombee_properties.py --preview
python recombee_items.py --preview
python recombee_users.py --preview
python recombee_interactions.py --preview
```

## Run the actual import

```bash
python recombee_properties.py
python recombee_items.py
python recombee_users.py
python recombee_interactions.py
```

Istoric:
```bash 
python prepare_data.py
D:\ACS5\SR\steam-game-recommender\prepare_data.py:45: UserWarning: This pattern is interpreted as a regular expression, and has match groups. To actually get the groups, use str.extract.
  excluded = games['title'].str.contains(EXCLUDE_TITLES, na=False)
Excluded 2106 games by title
Games with descriptions: 2085
Games with tags: 2424
Users with 10+ review rows: 5,769

FINAL DATASET (no Recombee API calls)
games: 2,500
users: 5,769
interactions: 94,134
duplicates_removed: 0
games_with_reviews: 1,845
positive: 74,680
negative: 19,454

Interactions by tier:
               count    sum
tier                       
less_reviewed    500   1466
mid             1250  12621
popular          750  80047

Saved to data\prepared/



python recombee_properties.py          
Dataset incarcat cu succes! Total randuri: 2500

Preview primele 3 randuri:
 app_id                              title date_release  win   mac  linux        rating  positive_ratio  user_reviews  price_final  price_original  discount  steam_deck    tier                                                                                                                                                                                                                                                                                                 description                                                                                                                                                                                                                                                                           tags  selected_review_count
    630                        Alien Swarm   2010-07-19 True False  False Very Positive              95           313         0.00            0.00       0.0        True     mid                                                                                                                                                                                                                                    Co-operative multiplayer game and complete code base available for free. ["Free to Play", "Co-op", "Action", "Multiplayer", "Online Co-Op", "Aliens", "Shooter", "Sci-fi", "Top-Down", "Top-Down Shooter", "Survival", "PvE", "Class-Based", "Third Person", "Team-Based", "Third-Person Shooter", "Moddable", "Singleplayer", "Strategy", "Adventure"]                    463
   1670 Iron Warriors: T - 72 Tank Command   2006-07-26 True False  False         Mixed              63           250         4.99            4.99       0.0        True     mid The most devastating mechanized armor to ever roll onto a battlefield is brought to life in Iron Warriors: T72-Tank Command. This epic combat simulator allows the player to command an entire platoon of tanks and ALL associated support units, or assume the role of ANY member in a complete tank crew!                                                                                                                                                                                                                ["Simulation", "Strategy", "Tanks", "Military", "Singleplayer"]                     11
   2400             The Ship: Murder Party   2006-07-11 True False  False Very Positive              83          2544         2.49            9.99      75.0        True popular                                                                                                                                                                                                                                                                   The Ship is a murder mystery multiplayer.                                   ["Multiplayer", "Indie", "First-Person", "Action", "Stealth", "RPG", "Mystery", "Assassin", "Funny", "Survival", "Simulation", "Singleplayer", "FPS", "Comedy", "Shooter", "Strategy", "Adventure", "Difficult", "Stylized", "Replay Value"]                    253

Se definesc proprietatile pentru anya-prod...
Proprietatea 'title' (string) a fost adaugata.
Proprietatea 'date_release' (timestamp) a fost adaugata.
Proprietatea 'price_final' (double) a fost adaugata.
Proprietatea 'positive_ratio' (double) a fost adaugata.
Proprietatea 'user_reviews' (int) a fost adaugata.
Proprietatea 'win' (boolean) a fost adaugata.
Proprietatea 'mac' (boolean) a fost adaugata.
Proprietatea 'linux' (boolean) a fost adaugata.
Proprietatea 'rating' (string) a fost adaugata.
Proprietatea 'description' (string) a fost adaugata.
Proprietatea 'tags' (set) a fost adaugata.

Proprietatile configurate in Recombee:
- date_release => timestamp
- description => string
- linux => boolean
- mac => boolean
- positive_ratio => double
- price_final => double
- rating => string
- tags => set
- title => string
- user_reviews => int
- win => boolean



python recombee_items.py          
Se pregatesc 2500 jocuri pentru anya-prod...
S-au trimis 250 jocuri...
S-au trimis 500 jocuri...
S-au trimis 750 jocuri...
S-au trimis 1000 jocuri...
S-au trimis 1250 jocuri...
S-au trimis 1500 jocuri...
S-au trimis 1750 jocuri...
S-au trimis 2000 jocuri...
S-au trimis 2250 jocuri...
S-au trimis 2500 jocuri...
Toate jocurile au fost trimise!



python recombee_users.py          
Se pregatesc 5769 utilizatori pentru anya-prod...
Toti utilizatorii au fost trimisi!



python recombee_interactions.py          
S-au incarcat 94134 ratinguri reale din dataset.
Se pregatesc 94134 interactiuni AddRating pentru anya-prod...
S-au trimis 250 interactiuni...
S-au trimis 500 interactiuni...
S-au trimis 750 interactiuni...
S-au trimis 1000 interactiuni...
(...)
S-au trimis 93500 interactiuni...
S-au trimis 93750 interactiuni...
S-au trimis 94000 interactiuni...
Toate interactiunile au fost trimise!
```