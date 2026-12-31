import numpy as np
import matplotlib.pyplot as plt
import time as t
import pandas as pd
from matplotlib.patches import Arc, Circle
from nba_api.stats.static import players
from nba_api.stats.endpoints import shotchartdetail

# finding NBA player


def find_player(name):
    matches = players.find_players_by_full_name(name)

    if len(matches) != 1:
        raise SystemExit(
            "Player not found")
    return matches[0]

# finding player shot data


def fetch_shots(pid, season, season_types):
    shot_tables, league_tables = [], []
    for season_type in ["Regular Season", "Playoffs"]:
        res = shotchartdetail.ShotChartDetail(
            team_id=0, player_id=pid, season_nullable=season,
            season_type_all_star=season_types,
            context_measure_simple="FGA",
            timeout=60)
    player_df, league_df = res.get_data_frames()[:2]
    if not player_df.empty:
        shot_tables.append(player_df.assign(season_type=season_type))
        league_tables.append(league_df)
    t.sleep(1)

    if not shot_tables:
        raise SystemExit("No shots found for that player and season.")

    return (pd.concat(shot_tables, ignore_index=True), pd.concat(league_tables, ignore_index=True))

# sunmmarzing player shot data


def summarize_shots(shots, league):
    value = np.where(shots.SHOT_TYPE.str.startswith("3"), 3, 2)
    shots["points"] = value * shots.SHOT_MADE_FLAG
    zones = shots.groupby("SHOT_ZONE_BASIC").agg(
        attempts=("points", "size"),
        fg_pct=("SHOT_MADE_FLAG", "mean"),
        pts_per_shot=("points", "mean"))
    l = league.groupby("SHOT_ZONE_BASIC")[["FGM", "FGA"]].sum()
    zones["league_fg_pct"] = l.FGM / l.FGA
    zones["vs_league"] = zones.fg_pct - zones.league_fg_pct
    return zones.sort_values("pts_per_shot", ascending=False)

# finding most and leat efficient shooting zones


def recommend(zones):
    enough = zones[zones.attempts >= 20]
    if len(enough) < 2:
        print("Not enough shots to make a recommendation.")
        return
    print("Most efficient zone:", enough.index[0])
    print("Second most efficient zone:", enough.index[1])
    print("Least efficient zone:", enough.index[-1])

# mapping the shot data


def draw_map(shots, title):
    fig, ax = plt.subplots(figsize=(7, 6.5))
    hb = ax.hexbin(shots.LOC_X, shots.LOC_Y, C=shots.points,
                   reduce_C_function=np.mean, gridsize=25, mincnt=4,
                   extent=(-250, 250, -50, 420))
    xy, values = hb.get_offsets(), hb.get_array()
    hb.remove()  # keep the calculations, discard the hexagons
    hb = ax.scatter(xy[:, 0], xy[:, 1], c=values, s=110, cmap="RdYlGn")
    ax.add_patch(Circle((0, 0), 10, fill=False))                # hoop
    ax.add_patch(Arc((0, 0), 475, 475, theta1=22,
                 theta2=158))   # three-point arc
    for x in (-220, 220):
        ax.plot([x, x], [-47.5, 90], color="black", lw=1)        # corner lines
    ax.set_xlim(-250, 250)
    ax.set_ylim(-50, 420)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title)
    fig.colorbar(hb, label="Points per shot")
    plt.show()


if __name__ == "__main__":
    player = find_player(input("Player name: "))
    season = input("Season (e.g. 2025-26): ")
    season_types = ["Regular Season"]
    if input("Include playoffs? (y/n): ").lower() == "y":
        season_types.append("Playoffs")

    shots, league = fetch_shots(player["id"], season, season_types)
    zones = summarize_shots(shots, league)
    print(zones.round(3))
    recommend(zones)
    draw_map(shots, f"{player['full_name']}, {season}")
