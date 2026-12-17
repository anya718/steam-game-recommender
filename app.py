import os
from datetime import datetime, timezone
import json

import uuid
from recombee_api_client.api_requests import AddRating

import pandas as pd
import streamlit as st
from recombee_api_client.api_client import RecombeeClient
from recombee_api_client.api_requests import ListItemRatings, ListUserRatings

from config import DB_NAME, REGION
from recombee_recommender import recommend_personal, recommend_popular, recommend_similar

GAMES_FILE = "data/prepared/games_prepared.csv"

st.set_page_config(page_title="Steam Game Recommender", page_icon="🎮", layout="wide")


@st.cache_data
def load_games():
    games = pd.read_csv(GAMES_FILE)
    games["app_id"] = games["app_id"].astype(str)
    return games.set_index("app_id", drop=False)


@st.cache_resource
def get_recombee():
    token = os.getenv("RECOMBEE_PRIVATE_TOKEN")
    if not token:
        raise ValueError("Set RECOMBEE_PRIVATE_TOKEN before starting Streamlit.")
    return RecombeeClient(DB_NAME, token, region=REGION)


@st.cache_data(ttl=300, show_spinner=False)
def game_ratings(game_id):
    return get_recombee().send(ListItemRatings(str(game_id)))


@st.cache_data(ttl=300, show_spinner=False)
def user_ratings(user_id):
    return get_recombee().send(ListUserRatings(str(user_id)))


@st.cache_data(ttl=300, show_spinner=False)
def similar_games(game_id):
    return recommend_similar(get_recombee(), game_id, 5)


@st.cache_data(ttl=300, show_spinner=False)
def personal_games(user_id):
    return recommend_personal(get_recombee(), user_id, 5)


def game_name(game_id, games):
    game_id = str(game_id)
    if game_id in games.index:
        return str(games.loc[game_id, "title"])
    return f"Game {game_id}"


def navigate(page, game_id=None, user_id=None):
    # Apply navigation changes before widgets are rendered in the next run.
    st.session_state["next_page"] = page
    if game_id is not None:
        st.session_state["next_game"] = str(game_id)
    if user_id is not None:
        st.session_state["next_user"] = str(user_id)
    st.rerun()


def rating_label(value):
    return "👍" if float(value) > 0 else "👎"


def date_label(timestamp):
    if timestamp is None:
        return ""
    try:
        return datetime.fromtimestamp(float(timestamp), tz=timezone.utc).strftime("%Y-%m-%d")
    except (ValueError, TypeError, OverflowError):
        return str(timestamp)


def show_game_list(recommendations, games, prefix):
    if not recommendations:
        st.info("No recommendations returned for this selection.")
        return
    for n, game in enumerate(recommendations, 1):
        game_id = str(game["id"])
        title = game.get("title") or game_name(game_id, games)
        left, right = st.columns([5, 1])
        with left:
            st.write(f"**{n}. {title}**  ·  Steam ID: {game_id}")
            info = []
            if game.get("rating"):
                info.append(str(game["rating"]))
            if game.get("price_final") is not None and pd.notna(game["price_final"]):
                info.append(f"${float(game['price_final']):.2f}")
            if info:
                st.caption(" · ".join(info))
        with right:
            if st.button("Open game", key=f"{prefix}_{n}_{game_id}"):
                navigate("Games", game_id=game_id)
        st.divider()


def show_game_page(games):
    st.header("Games")
    selected = st.selectbox(
        "Find a game by title or Steam ID",
        options=list(games.index),
        format_func=lambda id_: f"{game_name(id_, games)} ({id_})",
        key="selected_game",
    )
    item = games.loc[selected]
    st.subheader(str(item["title"]))
    st.caption(f"Steam ID: {selected}")

    details = []
    for key, label in (
        ("rating", "Steam rating"), ("positive_ratio", "Positive reviews (%)"),
        ("user_reviews", "Steam review count"), ("price_final", "Price (USD)"),
        ("date_release", "Release date"),
    ):
        if key in item and pd.notna(item[key]):
            details.append(f"**{label}:** {item[key]}")
    if details:
        st.markdown("  \n".join(details))
    platforms = [name for key, name in (("win", "Windows"), ("mac", "macOS"), ("linux", "Linux"))
                 if key in item and str(item[key]).lower() in ("true", "1")]
    if platforms:
        st.caption("Platforms: " + ", ".join(platforms))

    # Game description
    st.subheader("Description")
    description = item.get("description", "")
    if pd.notna(description) and description:
        st.write(description)
    else:
        st.write("No description available.")

    # Game tags
    st.subheader("Tags")
    tags = item.get("tags", "[]")

    if pd.notna(tags):
        tags = json.loads(tags) if isinstance(tags, str) else tags
        st.write(", ".join(tags) if tags else "No tags available.")
    else:
        st.write("No tags available.")

    st.subheader("Reviews from imported users")
    try:
        ratings = sorted(game_ratings(selected), key=lambda r: r.get("timestamp") or 0, reverse=True)
        st.caption(f"{len(ratings)} imported ratings · showing up to 20 newest")
        if not ratings:
            st.info("No imported user ratings for this game.")
        for index, entry in enumerate(ratings[:20]):
            user_id = str(entry["userId"])
            col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
            col1.write(f"User {user_id}")
            col2.write(rating_label(entry["rating"]))
            col3.write(date_label(entry.get("timestamp")))
            if col4.button("View user", key=f"review_user_{index}_{user_id}"):
                navigate("Users", user_id=user_id)
    except Exception as exc:
        st.error(f"Could not retrieve game ratings: {exc}")

    st.subheader("Similar games (Recombee)")
    try:
        show_game_list(similar_games(selected), games, "similar")
    except Exception as exc:
        st.error(f"Could not retrieve similar games: {exc}")


def show_user_page(games):
    st.header("Users")
    st.text_input("User ID", key="user_input", help="Use an ID imported from users_prepared.csv")
    if st.button("Load user"):
        st.session_state["selected_user"] = st.session_state["user_input"].strip()
    user_id = st.session_state.get("selected_user", "")
    if not user_id:
        st.info("Enter an imported user ID to view its review history and recommendations.")
        return
    st.subheader(f"User {user_id}")

    st.subheader("Reviewed games")
    try:
        ratings = sorted(user_ratings(user_id), key=lambda r: r.get("timestamp") or 0, reverse=True)
        st.caption(f"{len(ratings)} ratings · showing up to 30 newest")
        if not ratings:
            st.info("No ratings found for this user.")
        for index, entry in enumerate(ratings[:30]):
            item_id = str(entry["itemId"])
            col1, col2, col3, col4 = st.columns([5, 2, 2, 2])
            col1.write(game_name(item_id, games))
            col2.write(rating_label(entry["rating"]))
            col3.write(date_label(entry.get("timestamp")))
            if col4.button("View game", key=f"rated_game_{index}_{item_id}"):
                navigate("Games", game_id=item_id)
    except Exception as exc:
        st.error(f"Could not retrieve user ratings: {exc}")

    st.subheader("Personalized games (Recombee)")
    try:
        show_game_list(personal_games(user_id), games, "personal")
    except Exception as exc:
        st.error(f"Could not retrieve personalized recommendations: {exc}")


def show_popular_page(games):
    st.header("Popular Games")
    st.caption("Local ranking: positive_ratio × ln(1 + user_reviews).")
    show_game_list(recommend_popular(20), games, "popular")



def show_cold_start_page(games):
    st.header("Cold Start")

    # Each browser session gets its own demonstration user.
    if "cold_user_id" not in st.session_state:
        st.session_state["cold_user_id"] = "demo_" + uuid.uuid4().hex[:12]
        st.session_state["cold_liked"] = []

    user_id = st.session_state["cold_user_id"]
    liked = st.session_state["cold_liked"]

    if st.button("Start New Demo"):
        st.session_state["cold_user_id"] = "demo_" + uuid.uuid4().hex[:12]
        st.session_state["cold_liked"] = []
        st.rerun()

    st.caption(f"Demo user: {user_id}")
    st.write(f"Games liked: {len(liked)}")

    # Choose a game to rate.
    game_id = st.selectbox(
        "Choose a game you like",
        options=list(games.index),
        format_func=lambda id_: game_name(id_, games),
        key="cold_game",
    )

    if st.button("👍 Like this game"):
        if game_id not in liked:
            try:
                get_recombee().send(
                    AddRating(
                        user_id,
                        str(game_id),
                        1,
                        cascade_create=True,
                    )
                )
                liked.append(game_id)
                st.success("Rating saved in Recombee!")
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save rating: {exc}")
        else:
            st.info("You already liked this game.")

    st.divider()

    if len(liked) == 0:
        st.subheader("Popular games")
        st.info("No preferences yet. Showing popular games.")
        show_game_list(recommend_popular(5), games, "cold_popular")

    elif len(liked) < 3:
        st.subheader("Similar games")
        st.info("Using your latest liked game.")
        try:
            recommendations = recommend_similar(
                get_recombee(), liked[-1], 5
            )
            show_game_list(recommendations, games, "cold_similar")
        except Exception as exc:
            st.error(f"Could not get similar games: {exc}")

    else:
        st.subheader("Personalized recommendations")
        st.info("Using your ratings stored in Recombee.")
        try:
            recommendations = recommend_personal(
                get_recombee(), user_id, 5
            )
            show_game_list(recommendations, games, "cold_personal")
        except Exception as exc:
            st.error(f"Could not get personalized games: {exc}")



def main():
    st.title("🎮 Steam Game Recommender")
    games = load_games()

    # Navigation from Open game / View user buttons is applied before widgets appear.
    if "next_page" in st.session_state:
        st.session_state["page"] = st.session_state.pop("next_page")
    if "next_game" in st.session_state:
        st.session_state["selected_game"] = st.session_state.pop("next_game")
    if "next_user" in st.session_state:
        user_id = st.session_state.pop("next_user")
        st.session_state["selected_user"] = user_id
        st.session_state["user_input"] = user_id

    st.sidebar.radio(
    "Navigation",
    ["Games", "Users", "Popular", "Cold Start"],
    key="page"
)
    st.sidebar.caption(f"Steam recommendations for {len(games):,} games")

    if st.session_state["page"] == "Games":
        show_game_page(games)
    elif st.session_state["page"] == "Users":
        show_user_page(games)
    elif st.session_state["page"] == "Popular":
        show_popular_page(games)
    else:
        show_cold_start_page(games)


if __name__ == "__main__":
    main()
