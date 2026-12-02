
"""F1 Insight — run with: streamlit run app.py"""

import base64
import os
import re
from pathlib import Path

import altair as alt
import pandas as pd
import psycopg2
import streamlit as st


# ============================================================
# CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="F1 Insight",
    page_icon="🏎️",
    layout="wide",
)

RED = "#E10600"
TEAL = "#27F4D2"
MUTED = "#8b97b5"
LOGO_BG = "transparent"   # set to "#fff" if your team logos are dark and hard to see

BASE_DIR = Path(__file__).resolve().parent
DRIVER_DIR = BASE_DIR / "assets" / "drivers"
TEAM_DIR = BASE_DIR / "assets" / "teams"

TEAMS = {
    "mercedes": "#27F4D2",
    "ferrari": "#E8002D",
    "red bull": "#3671C6",
    "mclaren": "#FF8000",
    "alpine": "#FF87BC",
    "aston": "#229971",
    "williams": "#64C4FF",
    "haas": "#B6BABD",
    "alfa": "#C92D4B",
    "sauber": "#52E252",
    "alphatauri": "#6692FF",
    "cash app": "#6692FF",
    "rb f1": "#6692FF",
    "racing point": "#F596C8",
    "force india": "#F596C8",
    "renault": "#FFF500",
    "toro rosso": "#469BFF",
}


# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown(f"""
<style>
    .stApp {{
        background: #080D19;
    }}

    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1500px;
    }}

    h1 {{
        border-left: 5px solid {RED};
        padding-left: 14px;
        letter-spacing: -.025em;
    }}

    h2, h3 {{
        letter-spacing: -.02em;
    }}

    section[data-testid="stSidebar"] {{
        background: #0D1425;
        border-right: 1px solid #202B43;
    }}

    section[data-testid="stSidebar"] .block-container {{
        padding-top: 1.8rem;
    }}

    .brand {{
        font-size: 1.5rem;
        font-weight: 900;
        color: white;
    }}

    .brand span {{
        color: {RED};
    }}

    .eyebrow {{
        color: {TEAL};
        font-size: .72rem;
        font-weight: 800;
        letter-spacing: .16em;
        text-transform: uppercase;
    }}

    .muted {{
        color: {MUTED};
    }}

    .metric-card {{
        background: linear-gradient(145deg, #172239, #101729);
        border: 1px solid #293650;
        border-top: 3px solid {RED};
        border-radius: 14px;
        padding: 15px 17px;
        min-height: 112px;
        margin-bottom: 10px;
    }}

    .metric-label {{
        color: {MUTED};
        font-size: .72rem;
        font-weight: 750;
        letter-spacing: .1em;
        text-transform: uppercase;
    }}

    .metric-value {{
        color: white;
        font-size: 1.8rem;
        font-weight: 850;
        line-height: 1.25;
        margin-top: 5px;
    }}

    .metric-sub {{
        color: {MUTED};
        font-size: .8rem;
        margin-top: 4px;
    }}

    .driver-name {{
        color: white;
        font-size: 1.05rem;
        font-weight: 850;
        margin-top: 8px;
    }}

    .driver-team {{
        color: {MUTED};
        font-size: .82rem;
    }}

    .driver-number {{
        color: {TEAL};
        font-size: 1.35rem;
        font-weight: 900;
    }}

    .section-kicker {{
        color: {MUTED};
        font-size: .76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: .12em;
    }}

    div.stButton > button {{
        border-radius: 10px;
        border: 1px solid #34425D;
        font-weight: 750;
        min-height: 2.5rem;
        width: 100%;
        transition: all .15s ease;
    }}

    div.stButton > button:hover {{
        border-color: {TEAL};
        color: {TEAL};
    }}

    div.stButton > button[kind="primary"] {{
        background: {RED};
        border-color: {RED};
        color: white;
    }}

    div[data-testid="stMetric"] {{
        background: #121A2E;
        border: 1px solid #26334D;
        border-radius: 13px;
        padding: 12px 15px;
    }}

    div[data-testid="stDataFrame"] {{
        border: 1px solid #26334D;
        border-radius: 12px;
        overflow: hidden;
    }}

    .dcard {{ position: relative; display: flex; justify-content: space-between; height: 170px;
             border-radius: 14px; overflow: hidden; border: 1px solid #26334D; margin-bottom: 6px; }}
    .dinfo {{ padding: 14px 16px; display: flex; flex-direction: column; z-index: 1; }}
    .dfirst {{ color: #c7d0e5; font-size: .92rem; line-height: 1; }}
    .dlast {{ color: white; font-size: 1.45rem; font-weight: 850; line-height: 1.1; }}
    .dteam {{ display: flex; align-items: center; gap: 8px; margin-top: 8px; color: #c7d0e5; font-size: .82rem; }}
    .dlogo {{ height: 24px; max-width: 64px; object-fit: contain; background: {LOGO_BG}; border-radius: 6px; }}
    .dnum {{ margin-top: auto; font-size: 1.9rem; font-weight: 900; font-style: italic; }}
    .dface {{ height: 100%; width: 48%; object-fit: cover; object-position: top center; }}
    .dface.ini {{ display: flex; align-items: center; justify-content: center; font-size: 3rem;
                 font-weight: 800; opacity: .4; color: white; }}

    section[data-testid="stSidebar"] div.stButton > button {{
        width: 100%;
        height: 2.75rem;
        min-height: 2.75rem;
        padding: 0 .9rem;
        justify-content: flex-start;
        text-align: left;
        font-size: .92rem;
        background: transparent;
        border: none;
        box-shadow: none;
        color: #E6EAF2;
    }}

    section[data-testid="stSidebar"] div.stButton > button p {{
        margin: 0;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
    }}

    /* hover: slightly gray */
    section[data-testid="stSidebar"] div.stButton > button:hover {{
        background: rgba(255, 255, 255, 0.07);
        border: none;
        color: white;
    }}

    section[data-testid="stSidebar"] div.stButton > button:focus {{
        outline: none;
        box-shadow: none;
    }}

    section[data-testid="stSidebar"] div.stButton > button:active,
    section[data-testid="stSidebar"] div.stButton > button[kind="primary"],
    section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
        background: rgba(255, 255, 255, 0.16);
        border: none;
        box-shadow: none;
        color: white;
    }}

    section[data-testid="stSidebar"][aria-expanded="true"] {{
        min-width: 300px;
    }}
                 
    hr {{
        border-color: #26334D;
    }}
</style>
""", unsafe_allow_html=True)


# ============================================================
# DATABASE
# ============================================================

@st.cache_resource
def conn():
    connection = psycopg2.connect(
        os.getenv("DATABASE_URL", "dbname=f1insight")
    )
    connection.autocommit = True
    with connection.cursor() as cur:        # one-time speed-ups; safe to repeat
        for stmt in (
            "CREATE INDEX IF NOT EXISTS idx_race_year ON Race(year)",
            "CREATE INDEX IF NOT EXISTS idx_rr_driver ON RaceResult(driver_id)",
            "CREATE INDEX IF NOT EXISTS idx_rr_constructor ON RaceResult(constructor_id)",
            "CREATE INDEX IF NOT EXISTS idx_qr_driver ON QualifyingResult(driver_id)",
            "CREATE MATERIALIZED VIEW IF NOT EXISTS race_best_lap AS "
            "SELECT rr.race_id, MIN(lt.lap_time) AS best_lap FROM LapTime lt "
            "JOIN RaceResult rr ON rr.result_id = lt.result_id GROUP BY rr.race_id",
        ):
            cur.execute(stmt)
    return connection


@st.cache_data(ttl=300)
def q(sql, params=None):
    df = pd.read_sql_query(sql, conn(), params=params)

    # Convert PostgreSQL NUMERIC/Decimal values when possible.
    for column in df.columns:
        if df[column].dtype == object:
            try:
                df[column] = pd.to_numeric(df[column])
            except (ValueError, TypeError):
                pass

    return df


# ============================================================
# REUSABLE HELPERS
# ============================================================

def team_color(name):
    name = str(name or "").lower()

    return next(
        (color for key, color in TEAMS.items() if key in name),
        MUTED
    )


SUPPORTED = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".svg"}
MIME = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".avif": "image/avif", ".svg": "image/svg+xml"}
# Extra file-name guesses for teams whose database name differs from the logo file name.
ALIASES = {
    "redbull": ["redbullracing"], "rbf1": ["racingbulls", "rb", "visacashapprb", "alphatauri"],
    "cashapp": ["racingbulls", "rb", "alphatauri"], "alphatauri": ["racingbulls", "alphatauri"],
    "alfa": ["alfaromeo", "sauber"], "sauber": ["kicksauber", "sauber", "alfaromeo"],
    "racingpoint": ["racingpoint", "astonmartin"], "forceindia": ["forceindia", "racingpoint"],
    "tororosso": ["tororosso", "alphatauri", "racingbulls"], "renault": ["renault", "alpine"],
}


def normalize_filename(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


@st.cache_resource
def asset_index(kind):
    """List an asset folder ONCE (disk access is slow, especially under WSL /mnt/c)."""
    folder = BASE_DIR / "assets" / kind
    if not folder.exists():
        return {}
    return {normalize_filename(f.stem): f for f in folder.iterdir()
            if f.is_file() and f.suffix.lower() in SUPPORTED}


def find_asset(kind, *names):
    """Exact match first, then loose match (either name contained in the other)."""
    index, guesses = asset_index(kind), []
    for name in names:
        key = normalize_filename(name)
        guesses.append(key)
        for part, extra in ALIASES.items():
            if part in key:
                guesses += extra
    for g in guesses:
        if g in index:
            return index[g]
    for g in guesses:
        for key, path in index.items():
            if len(key) >= 3 and len(g) >= 3 and (key in g or g in key):
                return path
    return None


@st.cache_data(show_spinner=False)
def asset_uri(path, max_px=0):
    """Image file -> base64 data URI. Browsers show AVIF natively; PIL is only used (if it can) to shrink."""
    p = Path(path)
    data, mime = p.read_bytes(), MIME[p.suffix.lower()]
    if max_px and p.suffix.lower() != ".svg":
        try:
            import io
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            img.thumbnail((max_px, max_px))
            buf = io.BytesIO()
            img.save(buf, "WEBP", quality=85)
            data, mime = buf.getvalue(), "image/webp"
        except Exception:
            pass
    return f"data:{mime};base64," + base64.b64encode(data).decode()


def driver_image(first_name, last_name):
    path = find_asset("drivers", f"{first_name}{last_name}", last_name)
    return asset_uri(str(path), 420) if path else None


def team_image(team_name):
    path = find_asset("teams", team_name)
    return asset_uri(str(path), 180) if path else None


def driver_card_html(first, last, team, number):
    color = team_color(team)
    face, logo = driver_image(first, last), team_image(team)
    num = f"#{int(number):02d}" if pd.notna(number) else "#—"
    face_html = (f'<img class="dface" src="{face}">' if face
                 else f'<div class="dface ini">{first[:1]}{last[:1]}</div>')
    logo_html = f'<img class="dlogo" src="{logo}">' if logo else ""
    return (f'<div class="dcard" style="background:linear-gradient(120deg,{color}45,#121A2E 65%);'
            f'border-left:4px solid {color}"><div class="dinfo"><div class="dfirst">{first}</div>'
            f'<div class="dlast">{last}</div><div class="dteam">{logo_html}<span>{team or ""}</span></div>'
            f'<div class="dnum" style="color:{color}">{num}</div></div>{face_html}</div>')


def metric_card(label, value, sub="", accent=RED):
    st.markdown(
        f"""
        <div class="metric-card" style="border-top-color:{accent}">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_metrics(items):
    columns = st.columns(len(items))

    for column, item in zip(columns, items):
        with column:
            metric_card(*item)


def team_scale(names):
    names = list(dict.fromkeys(names))

    return alt.Scale(
        domain=names,
        range=[team_color(name) for name in names]
    )


def show_chart(chart, height=320):
    if chart is None:
        st.info("Not enough data to display this chart.")
    else:
        st.altair_chart(
            chart.properties(height=height)
        )


def race_picker(year, key="race_picker"):
    races = q("""
        SELECT race_id, round, race_name
        FROM Race
        WHERE year = %s
        ORDER BY round
    """, (year,))

    if races.empty:
        st.info("No races are available for this season.")
        return None, None

    labels = races.apply(
        lambda row: f"R{row['round']} · {row['race_name']}",
        axis=1
    )

    selected = st.selectbox(
        "Grand Prix",
        labels.tolist(),
        key=key
    )

    race_id = int(
        races.loc[labels == selected, "race_id"].iloc[0]
    )

    return race_id, selected


def bar_progress(df, column):
    if df.empty or column not in df:
        return {}

    maximum = max(float(df[column].max() or 0), 1)

    return {
        column: st.column_config.ProgressColumn(
            column.replace("_", " ").title(),
            min_value=0,
            max_value=maximum,
            format="%.1f"
        )
    }


# ============================================================
# STANDINGS QUERIES
# ============================================================

def driver_standings(year):
    return q("""
        SELECT
            d.driver_id,
            d.first_name || ' ' || d.last_name AS driver,
            (ARRAY_AGG(c.name ORDER BY r.round DESC))[1] AS team,
            SUM(rr.points) AS points,
            COUNT(*) FILTER (
                WHERE rr.finish_position = 1
            ) AS wins,
            COUNT(*) FILTER (
                WHERE rr.finish_position BETWEEN 1 AND 3
            ) AS podiums

        FROM RaceResult rr

        JOIN Race r
            ON r.race_id = rr.race_id

        JOIN Driver d
            ON d.driver_id = rr.driver_id

        JOIN Constructor c
            ON c.constructor_id = rr.constructor_id

        WHERE r.year = %s

        GROUP BY
            d.driver_id,
            d.first_name,
            d.last_name

        ORDER BY points DESC, wins DESC
    """, (year,))


def constructor_standings(year):
    return q("""
        SELECT *
        FROM (
            SELECT
                c.constructor_id,
                c.name AS constructor,
                r.year,
                SUM(rr.points) AS points,

                COUNT(*) FILTER (
                    WHERE rr.finish_position = 1
                ) AS wins,

                SUM(rr.points) - LAG(SUM(rr.points)) OVER (
                    PARTITION BY c.constructor_id
                    ORDER BY r.year
                ) AS change_vs_prev_season

            FROM RaceResult rr

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Constructor c
                ON c.constructor_id = rr.constructor_id

            GROUP BY
                c.constructor_id,
                c.name,
                r.year
        ) standings

        WHERE year = %s

        ORDER BY points DESC
    """, (year,))


# ============================================================
# DRIVER DIRECTORY QUERY
# ============================================================

def get_driver_directory(year):
    """
    Gets drivers who competed in the selected season.

    The driver's team and number come from their latest
    RaceResult in that season.
    """

    return q("""
        SELECT
            d.driver_id,
            d.first_name,
            d.last_name,
            d.code,
            latest.car_number,
            latest.team,
            latest.constructor_id

        FROM Driver d

        JOIN LATERAL (
            SELECT
                rr.car_number,
                c.name AS team,
                c.constructor_id

            FROM RaceResult rr

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Constructor c
                ON c.constructor_id = rr.constructor_id

            WHERE
                rr.driver_id = d.driver_id
                AND r.year = %s

            ORDER BY
                r.race_date DESC,
                r.round DESC

            LIMIT 1

        ) latest ON TRUE

        ORDER BY d.last_name, d.first_name
    """, (year,))


def open_driver_profile(driver_id):
    st.session_state.selected_driver_id = int(driver_id)
    st.session_state.page = "Driver Profile"
    st.rerun()


# ============================================================
# NAVIGATION
# ============================================================

NAVIGATION = {
    "Home": "🏠",
    "Drivers": "🏎️",
    "Race Explorer": "🏁",
    "Head 2 Head": "⚔️",
    "Constructor Analysis": "🏆",
    "Lap & Pit Analysis": "⏱️",
}

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "selected_driver_id" not in st.session_state:
    st.session_state.selected_driver_id = None


st.sidebar.markdown(
    '<div class="brand">🏎️ F1 <span>INSIGHT</span></div>',
    unsafe_allow_html=True
)

st.sidebar.markdown(
    '<div class="eyebrow" style="margin-top:25px">MAIN MENU</div>',
    unsafe_allow_html=True
)

# Buttons are used instead of a radio menu so that selecting
# a driver profile does not conflict with the navigation state.
for nav_item, icon in NAVIGATION.items():

    if st.sidebar.button(
        f"{icon}   {nav_item}",
        key=f"nav_{nav_item}",
        type="primary" if st.session_state.page == nav_item else "secondary"
    ):
        st.session_state.page = nav_item
        st.session_state.selected_driver_id = None
        st.rerun()


st.sidebar.divider()

seasons = q("""
    SELECT year
    FROM Season
    ORDER BY year DESC
""")["year"].tolist()

if not seasons:
    st.error("No seasons were found. Load your season data first.")
    st.stop()

default_season = st.session_state.get("selected_season", seasons[0])

if default_season not in seasons:
    default_season = seasons[0]

year = st.sidebar.selectbox(
    "Season",
    seasons,
    index=seasons.index(default_season),
    format_func=lambda value: f"{value} Season",
    key="selected_season"
)

st.sidebar.divider()
st.sidebar.caption("F1 INSIGHT · RACE DATA EXPLORER")
st.sidebar.caption(
    "Explore drivers, teams, race weekends, and performance trends."
)


# ============================================================
# PAGE HEADER
# ============================================================

page = st.session_state.page

PAGE_TITLES = {
    "Home": "F1 Insight",
    "Drivers": "Driver Directory",
    "Driver Profile": "Driver Profile",
    "Race Explorer": "Race Explorer",
    "Head 2 Head": "Head 2 Head",
    "Constructor Analysis": "Constructor Analysis",
    "Lap & Pit Analysis": "Lap & Pit Analysis",
}

st.markdown(
    f'<div class="eyebrow">{year} SEASON · FORMULA 1</div>',
    unsafe_allow_html=True
)

st.title(PAGE_TITLES.get(page, page))

st.caption(
    "Race data, driver performance, and constructor analytics in one place."
)

st.divider()


# ============================================================
# HOME
# ============================================================

if page == "Home":

    drivers = driver_standings(year)
    constructors = constructor_standings(year)

    poles = q("""
        SELECT
            d.first_name || ' ' || d.last_name AS driver,
            COUNT(*) AS poles

        FROM QualifyingResult qr

        JOIN Race r
            ON r.race_id = qr.race_id

        JOIN Driver d
            ON d.driver_id = qr.driver_id

        WHERE
            r.year = %s
            AND qr.position = 1

        GROUP BY
            d.driver_id,
            d.first_name,
            d.last_name

        ORDER BY poles DESC
        LIMIT 1
    """, (year,))

    race_count = int(
        q(
            "SELECT COUNT(*) AS n FROM Race WHERE year = %s",
            (year,)
        ).iloc[0]["n"]
    )

    if drivers.empty:

        st.info(f"No race-result data is available for {year} yet.")

    else:

        leader = drivers.iloc[0]

        most_wins = drivers.sort_values(
            ["wins", "points"],
            ascending=False
        ).iloc[0]

        constructor_leader = (
            constructors.iloc[0]
            if not constructors.empty
            else None
        )

        show_metrics([
            (
                "Drivers' leader",
                leader["driver"].split()[-1],
                f'{leader["points"]:.1f} points',
                TEAL
            ),
            (
                "Constructors' leader",
                constructor_leader["constructor"]
                if constructor_leader is not None else "—",
                f'{constructor_leader["points"]:.1f} points'
                if constructor_leader is not None else "No data",
                team_color(constructor_leader["constructor"])
                if constructor_leader is not None else RED
            ),
            (
                "Most wins",
                most_wins["driver"].split()[-1],
                f'{int(most_wins["wins"])} victories',
                "#FFD700"
            ),
            (
                "Most poles",
                poles.iloc[0]["driver"].split()[-1]
                if not poles.empty else "—",
                f'{int(poles.iloc[0]["poles"])} poles'
                if not poles.empty else "No data",
                "#A8B8D8"
            ),
            (
                "Race weekends",
                race_count,
                f"In the {year} season",
                RED
            ),
        ])

        left, right = st.columns([1.1, 1])

        with left:
            st.subheader("Driver standings")

            st.dataframe(
                drivers[
                    ["driver", "team", "points", "wins", "podiums"]
                ].head(10),
                hide_index=True,
                column_config=bar_progress(drivers, "points")
            )

        with right:
            st.subheader("Constructor standings")

            if constructors.empty:
                st.info("No constructor results available.")
            else:
                st.dataframe(
                    constructors[
                        ["constructor", "points", "wins"]
                    ].head(10),
                    hide_index=True,
                    column_config=bar_progress(
                        constructors,
                        "points"
                    )
                )

        st.subheader("Top 10 drivers by points")

        chart = alt.Chart(drivers.head(10)).mark_bar(
            cornerRadiusEnd=5
        ).encode(
            y=alt.Y("driver:N", sort="-x", title=None),
            x=alt.X("points:Q", title="Championship points"),
            color=alt.value(RED),
            tooltip=[
                "driver",
                "team",
                "points",
                "wins",
                "podiums"
            ]
        )

        show_chart(chart, 330)


# ============================================================
# DRIVERS DIRECTORY
# ============================================================

elif page == "Drivers":

    directory = get_driver_directory(year)

    if directory.empty:

        st.info(f"No driver entries were found for {year}.")

    else:

        search = st.text_input(
            "Search drivers",
            placeholder="Search by driver name or constructor..."
        )

        filtered = directory.copy()

        if search.strip():

            mask = (
                filtered["first_name"].str.contains(
                    search,
                    case=False,
                    na=False
                )
                |
                filtered["last_name"].str.contains(
                    search,
                    case=False,
                    na=False
                )
                |
                filtered["team"].str.contains(
                    search,
                    case=False,
                    na=False
                )
            )

            filtered = filtered[mask]

        st.markdown(
            f'<div class="section-kicker">'
            f'{len(filtered)} DRIVERS · {year} SEASON'
            f'</div>',
            unsafe_allow_html=True
        )

        st.write("")

        for start in range(0, len(filtered), 3):
            row = filtered.iloc[start:start + 3]
            for column, driver in zip(st.columns(3), row.itertuples()):
                with column:
                    st.markdown(
                        driver_card_html(driver.first_name, driver.last_name,
                                         driver.team, driver.car_number),
                        unsafe_allow_html=True,
                    )
                    if st.button("View profile →", key=f"profile_{int(driver.driver_id)}", type="primary"):
                        open_driver_profile(driver.driver_id)


# ============================================================
# DRIVER PROFILE
# ============================================================

elif page == "Driver Profile":

    driver_id = st.session_state.selected_driver_id

    if driver_id is None:

        st.warning("Select a driver from the Drivers page first.")

        if st.button("← Back to Drivers"):
            st.session_state.page = "Drivers"
            st.rerun()

    else:

        driver_info = q("""
            SELECT
                driver_id,
                first_name,
                last_name,
                code,
                nationality,
                date_of_birth

            FROM Driver
            WHERE driver_id = %s
        """, (driver_id,))

        if driver_info.empty:

            st.error("Driver could not be found.")

        else:

            driver = driver_info.iloc[0]

            current = q("""
                SELECT
                    c.name AS team,
                    rr.car_number

                FROM RaceResult rr

                JOIN Race r
                    ON r.race_id = rr.race_id

                JOIN Constructor c
                    ON c.constructor_id = rr.constructor_id

                WHERE
                    rr.driver_id = %s
                    AND r.year = %s

                ORDER BY
                    r.race_date DESC,
                    r.round DESC

                LIMIT 1
            """, (driver_id, year))

            team = (
                current.iloc[0]["team"]
                if not current.empty
                else "Team unavailable"
            )

            number = (
                current.iloc[0]["car_number"]
                if not current.empty
                else None
            )

            portrait = driver_image(
                driver["first_name"],
                driver["last_name"]
            )

            # Back button
            if st.button("← All drivers"):
                st.session_state.page = "Drivers"
                st.rerun()

            # Driver header
            left, right = st.columns([1, 3])

            with left:

                if portrait:
                    st.markdown(f'<img src="{portrait}" style="width:100%;border-radius:12px">', unsafe_allow_html=True)
                else:
                    st.markdown("## 🏎️")

            with right:

                st.markdown(
                    '<div class="eyebrow">DRIVER PROFILE</div>',
                    unsafe_allow_html=True
                )

                st.markdown(
                    f"## {driver['first_name']} "
                    f"{driver['last_name']}"
                )

                number_text = (
                    f"#{int(number)}"
                    if pd.notna(number)
                    else "#—"
                )

                st.markdown(
                    f"**{team}** · Car number **{number_text}**"
                )

                st.caption(
                    f'{driver["code"] or "No driver code"} '
                    f'· {driver["nationality"] or "Nationality unavailable"}'
                )

            st.divider()

            # ------------------------------------------------
            # CAREER STATISTICS
            # ------------------------------------------------

            career = q("""
                SELECT
                    COUNT(*) AS starts,

                    COUNT(*) FILTER (
                        WHERE finish_position = 1
                    ) AS wins,

                    COUNT(*) FILTER (
                        WHERE finish_position BETWEEN 1 AND 3
                    ) AS podiums,

                    COUNT(*) FILTER (
                        WHERE finish_position IS NULL
                    ) AS unclassified,

                    COALESCE(SUM(points), 0) AS points

                FROM RaceResult

                WHERE driver_id = %s
            """, (driver_id,))

            poles = q("""
                SELECT COUNT(*) AS poles

                FROM QualifyingResult

                WHERE
                    driver_id = %s
                    AND position = 1
            """, (driver_id,))

            stats = career.iloc[0]

            show_metrics([
                (
                    "Grand Prix wins",
                    int(stats["wins"]),
                    "Career total",
                    RED
                ),
                (
                    "Podiums",
                    int(stats["podiums"]),
                    "Career total",
                    TEAL
                ),
                (
                    "Pole positions",
                    int(poles.iloc[0]["poles"]),
                    "Career total",
                    "#A8B8D8"
                ),
                (
                    "Grand Prix starts",
                    int(stats["starts"]),
                    f'{int(stats["unclassified"])} unclassified',
                    "#FFD700"
                ),
                (
                    "Career points",
                    f'{stats["points"]:.1f}',
                    "Across recorded seasons",
                    RED
                ),
            ])

            # ------------------------------------------------
            # GRAND PRIX WINS BY SEASON
            # ------------------------------------------------

            wins_by_year = q("""
                SELECT
                    r.year,
                    COUNT(*) AS wins

                FROM RaceResult rr

                JOIN Race r
                    ON r.race_id = rr.race_id

                WHERE
                    rr.driver_id = %s
                    AND rr.finish_position = 1

                GROUP BY r.year
                ORDER BY r.year
            """, (driver_id,))

            st.subheader("Grand Prix wins by season")

            if wins_by_year.empty:

                st.info("No Grand Prix wins recorded.")

            else:

                chart = alt.Chart(wins_by_year).mark_bar(
                    cornerRadiusEnd=4,
                    color=RED
                ).encode(
                    x=alt.X("year:O", title="Season"),
                    y=alt.Y("wins:Q", title="Grand Prix wins"),
                    tooltip=["year", "wins"]
                )

                show_chart(chart, 260)

            # ------------------------------------------------
            # POINTS PER SEASON
            # ------------------------------------------------

            points_year = q("""
                SELECT
                    r.year,
                    SUM(rr.points) AS points

                FROM RaceResult rr

                JOIN Race r
                    ON r.race_id = rr.race_id

                WHERE rr.driver_id = %s

                GROUP BY r.year
                ORDER BY r.year
            """, (driver_id,))

            points_year["previous_points"] = (
                points_year["points"].shift(1)
            )

            points_year["change"] = (
                points_year["points"]
                - points_year["previous_points"]
            )

            selected_points = points_year[
                points_year["year"] == year
            ]

            previous_points = points_year[
                points_year["year"] == year - 1
            ]

            current_total = (
                float(selected_points.iloc[0]["points"])
                if not selected_points.empty
                else 0.0
            )

            previous_total = (
                float(previous_points.iloc[0]["points"])
                if not previous_points.empty
                else None
            )

            change = (
                current_total - previous_total
                if previous_total is not None
                else None
            )

            st.subheader(f"{year} season points")

            show_metrics([
                (
                    "Season points",
                    f"{current_total:.1f}",
                    f"In {year}",
                    TEAL
                ),
                (
                    "Change vs. previous season",
                    f"{change:+.1f}" if change is not None else "N/A",
                    f"Compared with {year - 1}"
                    if change is not None
                    else "No previous-season data",
                    TEAL if change is not None and change >= 0 else RED
                ),
            ])

            if not points_year.empty:

                chart = alt.Chart(points_year).mark_bar(
                    cornerRadiusEnd=4
                ).encode(
                    x=alt.X("year:O", title="Season"),
                    y=alt.Y("points:Q", title="Championship points"),
                    color=alt.condition(
                        alt.datum.year == year,
                        alt.value(RED),
                        alt.value("#52627E")
                    ),
                    tooltip=["year", "points", "change"]
                )

                show_chart(chart, 270)

            # ------------------------------------------------
            # CUMULATIVE POINTS VS PREVIOUS SEASON
            # ------------------------------------------------

            evolution = q("""
                SELECT
                    r.year,
                    r.round,

                    SUM(rr.points) OVER (
                        PARTITION BY r.year
                        ORDER BY r.round
                        ROWS BETWEEN UNBOUNDED PRECEDING
                        AND CURRENT ROW
                    ) AS cumulative_points

                FROM RaceResult rr

                JOIN Race r
                    ON r.race_id = rr.race_id

                WHERE
                    rr.driver_id = %s
                    AND r.year IN (%s, %s)

                ORDER BY r.year, r.round
            """, (driver_id, year - 1, year))

            st.subheader("Points evolution vs. previous season")

            if evolution.empty:

                st.info("No points progression data for these seasons.")

            else:

                evolution["season"] = (
                    evolution["year"].astype(str)
                )

                chart = alt.Chart(evolution).mark_line(
                    point=True,
                    strokeWidth=3
                ).encode(
                    x=alt.X("round:O", title="Race round"),
                    y=alt.Y(
                        "cumulative_points:Q",
                        title="Cumulative points"
                    ),
                    color=alt.Color(
                        "season:N",
                        scale=alt.Scale(
                            domain=[str(year - 1), str(year)],
                            range=["#8290AA", RED]
                        ),
                        title="Season"
                    ),
                    tooltip=[
                        "season",
                        "round",
                        "cumulative_points"
                    ]
                )

                show_chart(chart, 320)

            # ------------------------------------------------
            # RACE FINISH DISTRIBUTION
            # ------------------------------------------------

            finish = q("""
                SELECT
                    CASE
                        WHEN finish_position IS NULL
                        THEN 'DNF / Not classified'
                        ELSE 'P' || finish_position::text
                    END AS result,

                    CASE
                        WHEN finish_position IS NULL
                        THEN 99
                        ELSE finish_position
                    END AS sort_order,

                    COUNT(*) AS races

                FROM RaceResult

                WHERE driver_id = %s

                GROUP BY result, sort_order

                ORDER BY sort_order
            """, (driver_id,))

            st.subheader("Race finish position distribution")

            if finish.empty:

                st.info("No race finish data available.")

            else:

                finish["bar_color"] = finish["sort_order"].map(
                    lambda order: TEAL if order == 1
                    else "#667085" if order == 99
                    else RED
                )

                chart = alt.Chart(finish).mark_bar(
                    cornerRadiusEnd=3
                ).encode(
                    x=alt.X(
                        "result:N",
                        sort=list(finish["result"]),   # SQL already orders P1, P2, ... DNF
                        title="Finish position"
                    ),
                    y=alt.Y("races:Q", title="Number of races"),
                    color=alt.Color("bar_color:N", scale=None, legend=None),
                    tooltip=["result", "races"]
                )

                show_chart(chart, 310)


# ============================================================
# RACE EXPLORER
# ============================================================

elif page == "Race Explorer":

    race_id, label = race_picker(
        year,
        key="race_explorer_picker"
    )

    if race_id is not None:

        df = q("""
            SELECT
                rr.finish_position AS pos,
                rr.grid_position AS grid,
                d.code,
                d.first_name || ' ' || d.last_name AS driver,
                c.name AS team,
                rr.points,
                s.description AS status,
                rr.laps_completed AS laps,
                rr.fastest_lap_time AS fastest_lap_s

            FROM RaceResult rr

            JOIN Driver d
                ON d.driver_id = rr.driver_id

            JOIN Constructor c
                ON c.constructor_id = rr.constructor_id

            JOIN Status s
                ON s.status_id = rr.status_id

            WHERE rr.race_id = %s

            ORDER BY
                rr.finish_position NULLS LAST,
                rr.laps_completed DESC
        """, (race_id,))

        if df.empty:

            st.info("No results have been loaded for this race.")

        else:

            podium = (
                df.dropna(subset=["pos"])
                .sort_values("pos")
                .head(3)
            )

            show_metrics([
                (
                    f"P{int(row.pos)}",
                    row.driver.split()[-1],
                    row.team,
                    team_color(row.team)
                )
                for row in podium.itertuples()
            ])

            t1, t2, t3, t4 = st.tabs([
                "Finishing order",
                "Starting grid",
                "Fastest laps",
                "Positions gained"
            ])

            with t1:

                st.dataframe(
                    df[
                        [
                            "pos", "code", "driver",
                            "team", "points", "status", "laps"
                        ]
                    ],
                    hide_index=True
                )

            with t2:

                grid = df.assign(
                    sort_grid=df["grid"].replace(0, 999)
                ).sort_values("sort_grid")

                st.dataframe(
                    grid[["grid", "code", "driver", "team"]],
                    hide_index=True
                )

            with t3:

                fastest = (
                    df.dropna(subset=["fastest_lap_s"])
                    .sort_values("fastest_lap_s")
                    .head(10)
                )

                st.dataframe(
                    fastest[
                        ["code", "driver", "team", "fastest_lap_s"]
                    ],
                    hide_index=True
                )

            with t4:

                gained = df[
                    (df["grid"] > 0) & df["pos"].notna()
                ].copy()

                gained["gained"] = (
                    gained["grid"] - gained["pos"].astype(float)
                )

                if gained.empty:

                    st.info("No grid-to-finish data available.")

                else:

                    chart = alt.Chart(gained).mark_bar().encode(
                        x=alt.X(
                            "code:N",
                            sort=alt.EncodingSortField(
                                "gained",
                                order="descending"
                            ),
                            title=None
                        ),
                        y=alt.Y(
                            "gained:Q",
                            title="Positions gained"
                        ),
                        color=alt.condition(
                            alt.datum.gained >= 0,
                            alt.value(TEAL),
                            alt.value(RED)
                        ),
                        tooltip=[
                            "driver", "team", "grid", "pos", "gained"
                        ]
                    )

                    show_chart(chart, 320)


# ============================================================
# DRIVER COMPARISON
# ============================================================

elif page == "Head 2 Head":

    drv = q("""
        SELECT
            driver_id,
            first_name || ' ' || last_name AS name

        FROM Driver

        ORDER BY last_name, first_name
    """)

    if len(drv) < 2:

        st.info("At least two drivers are needed for a comparison.")

    else:

        names = dict(zip(drv["name"], drv["driver_id"]))
        name_list = list(names)

        c1, c2, c3 = st.columns([1, 1, 1.4])

        d1 = c1.selectbox(
            "Driver A",
            name_list,
            key="compare_driver_a"
        )

        d2 = c2.selectbox(
            "Driver B",
            name_list,
            index=1,
            key="compare_driver_b"
        )

        y1, y2 = c3.select_slider(
            "Season range",
            options=sorted(seasons),
            value=(min(seasons), max(seasons)),
            key="compare_seasons"
        )

        ids = [int(names[d1]), int(names[d2])]

        stats = q("""
            SELECT
                d.first_name || ' ' || d.last_name AS driver,
                COUNT(*) AS races,

                COUNT(*) FILTER (
                    WHERE rr.finish_position = 1
                ) AS wins,

                COUNT(*) FILTER (
                    WHERE rr.finish_position BETWEEN 1 AND 3
                ) AS podiums,

                ROUND(AVG(rr.finish_position), 2) AS avg_finish,
                ROUND(AVG(qr.position), 2) AS avg_qualifying

            FROM RaceResult rr

            JOIN Driver d
                ON d.driver_id = rr.driver_id

            JOIN Race r
                ON r.race_id = rr.race_id

            LEFT JOIN QualifyingResult qr
                ON qr.race_id = rr.race_id
                AND qr.driver_id = rr.driver_id

            WHERE
                rr.driver_id = ANY(%s)
                AND r.year BETWEEN %s AND %s

            GROUP BY
                d.driver_id,
                d.first_name,
                d.last_name
        """, (ids, y1, y2))

        pace = q("""
            SELECT
                d.first_name || ' ' || d.last_name AS driver,

                ROUND(
                    AVG(
                        lt.lap_time / best.best_lap * 100 - 100
                    )::numeric,
                    3
                ) AS pct_off_best,

                ROUND(
                    STDDEV(
                        lt.lap_time / best.best_lap * 100 - 100
                    )::numeric,
                    3
                ) AS consistency

            FROM LapTime lt

            JOIN RaceResult rr
                ON rr.result_id = lt.result_id

            JOIN race_best_lap best
                ON best.race_id = rr.race_id

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Driver d
                ON d.driver_id = rr.driver_id

            WHERE
                rr.driver_id = ANY(%s)
                AND r.year BETWEEN %s AND %s
                AND lt.lap_time < best.best_lap * 1.07

            GROUP BY
                d.driver_id,
                d.first_name,
                d.last_name
        """, (ids, y1, y2))

        stats = stats.merge(
            pace,
            on="driver",
            how="left"
        )

        for name, accent in [(d1, RED), (d2, TEAL)]:

            row = stats[stats["driver"] == name]

            st.subheader(name)

            if row.empty:
                st.info("No race data in this season range.")
                continue

            r = row.iloc[0]

            show_metrics([
                (
                    "Wins",
                    int(r["wins"]),
                    f'{int(r["races"])} race entries',
                    accent
                ),
                (
                    "Podiums",
                    int(r["podiums"]),
                    "P1–P3 finishes",
                    accent
                ),
                (
                    "Average finish",
                    f'{r["avg_finish"]:.2f}'
                    if pd.notna(r["avg_finish"]) else "N/A",
                    "Lower is better",
                    accent
                ),
                (
                    "Average qualifying",
                    f'{r["avg_qualifying"]:.2f}'
                    if pd.notna(r["avg_qualifying"]) else "N/A",
                    "Lower is better",
                    accent
                ),
                (
                    "Pace vs. best lap",
                    f'+{r["pct_off_best"]:.2f}%'
                    if pd.notna(r["pct_off_best"]) else "N/A",
                    "Average percentage off race-best lap",
                    accent
                ),
            ])

        cumulative = q("""
            SELECT
                r.race_date,
                d.first_name || ' ' || d.last_name AS driver,

                SUM(rr.points) OVER (
                    PARTITION BY rr.driver_id, r.year
                    ORDER BY r.race_date, r.round
                ) AS cumulative_points

            FROM RaceResult rr

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Driver d
                ON d.driver_id = rr.driver_id

            WHERE
                rr.driver_id = ANY(%s)
                AND r.year BETWEEN %s AND %s
        """, (ids, y1, y2))

        st.subheader("Cumulative points")

        if cumulative.empty:

            st.info("No points data for this comparison.")

        else:

            chart = alt.Chart(cumulative).mark_line(
                strokeWidth=3
            ).encode(
                x=alt.X("race_date:T", title=None),
                y=alt.Y("cumulative_points:Q", title="Points"),
                color=alt.Color(
                    "driver:N",
                    scale=alt.Scale(
                        domain=[d1, d2],
                        range=[RED, TEAL]
                    )
                ),
                tooltip=[
                    "driver",
                    "race_date",
                    "cumulative_points"
                ]
            )

            show_chart(chart, 340)


# ============================================================
# CONSTRUCTOR ANALYSIS
# ============================================================

elif page == "Constructor Analysis":

    constructors = constructor_standings(year)

    if constructors.empty:

        st.info(f"No constructor results are available for {year}.")

    else:

        st.subheader("Constructor championship")

        # Constructor cards with logos.
        for start in range(0, len(constructors), 2):

            row = constructors.iloc[start:start + 2]
            columns = st.columns(2)

            for column, (_, item) in zip(columns, row.iterrows()):

                with column:

                    with st.container(border=True):

                        logo = team_image(item["constructor"])

                        logo_col, info_col = st.columns([1, 3])

                        with logo_col:
                            if logo:
                                st.markdown(f'<img src="{logo}" style="width:85px;background:{LOGO_BG};border-radius:8px">', unsafe_allow_html=True)

                        with info_col:

                            st.markdown(f"**{item['constructor']}**")
                            st.markdown(f"### {item['points']:.1f} pts")

                            change = item["change_vs_prev_season"]

                            if pd.notna(change):
                                st.caption(
                                    f"{change:+.1f} points vs. previous season"
                                )

                            maximum = max(
                                float(constructors["points"].max()),
                                1
                            )

                            st.progress(
                                min(float(item["points"]) / maximum, 1.0)
                            )

        left, right = st.columns([1, 1.3])

        with left:

            st.subheader("Standings")

            st.dataframe(
                constructors[
                    [
                        "constructor",
                        "points",
                        "wins",
                        "change_vs_prev_season"
                    ]
                ],
                hide_index=True
            )

        with right:

            st.subheader("Points comparison")

            names = constructors["constructor"].tolist()
            wide = pd.DataFrame(0.0, index=names, columns=names)
            for name, pts in zip(names, constructors["points"]):
                wide.loc[name, name] = float(pts)

            st.bar_chart(
                wide,
                horizontal=True,
                color=[team_color(n) for n in names],
                height=max(250, 35 * len(names)),
            )

        st.subheader("Cumulative points by round")

        cumulative = q("""
            SELECT
                r.round,
                c.name AS constructor,

                SUM(SUM(rr.points)) OVER (
                    PARTITION BY c.constructor_id
                    ORDER BY r.round
                ) AS points

            FROM RaceResult rr

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Constructor c
                ON c.constructor_id = rr.constructor_id

            WHERE r.year = %s

            GROUP BY
                c.constructor_id,
                c.name,
                r.round
        """, (year,))

        if cumulative.empty:
            st.info("No round-by-round points data for this season.")
        else:
            wide = cumulative.pivot(index="round", columns="constructor", values="points")
            st.line_chart(
                wide,
                color=[team_color(c) for c in wide.columns],
                height=360,
            )


# ============================================================
# LAP AND PIT ANALYSIS
# ============================================================

elif page == "Lap & Pit Analysis":

    t1, t2, t3 = st.tabs([
        "Pit stops",
        "Lap times",
        "Consistency"
    ])

    # --------------------------------------------------------
    # PIT STOPS
    # --------------------------------------------------------

    with t1:

        mode = st.radio(
            "Show average pit stop for a",
            ["Constructor", "Driver"],
            horizontal=True,
            key="pit_mode"
        )

        if mode == "Constructor":

            options = q("""
                SELECT DISTINCT c.constructor_id, c.name
                FROM PitStop ps
                JOIN RaceResult rr ON rr.result_id = ps.result_id
                JOIN Race r ON r.race_id = rr.race_id
                JOIN Constructor c ON c.constructor_id = rr.constructor_id
                WHERE r.year = %s
                  AND ps.pit_duration IS NOT NULL
                  AND ps.pit_duration < 60
                ORDER BY c.name
            """, (year,))

            if options.empty:

                st.info(f"No pit-stop data for {year}. Try another season "
                        "or finish loading pit stops.")

            else:

                name = st.selectbox(
                    "Constructor",
                    options["name"].tolist(),
                    key="pit_constructor"
                )
                cid = int(options.loc[options["name"] == name,
                                      "constructor_id"].iloc[0])

                everyone = q("""
                    SELECT c.constructor_id,
                           c.name AS constructor,
                           COUNT(*) AS stops,
                           ROUND(AVG(ps.pit_duration), 3) AS avg_seconds,
                           ROUND(MIN(ps.pit_duration), 3) AS best_seconds
                    FROM PitStop ps
                    JOIN RaceResult rr ON rr.result_id = ps.result_id
                    JOIN Race r ON r.race_id = rr.race_id
                    JOIN Constructor c ON c.constructor_id = rr.constructor_id
                    WHERE r.year = %s
                      AND ps.pit_duration IS NOT NULL
                      AND ps.pit_duration < 60
                    GROUP BY c.constructor_id, c.name
                    ORDER BY avg_seconds
                """, (year,))
                everyone["rank"] = range(1, len(everyone) + 1)
                mine = everyone[everyone["constructor_id"] == cid].iloc[0]
                accent = team_color(name)

                show_metrics([
                    ("Average pit stop", f'{mine["avg_seconds"]:.3f} s',
                     f"{name}, {year}", accent),
                    ("Fastest stop", f'{mine["best_seconds"]:.3f} s',
                     "Best of the season", accent),
                    ("Total stops", int(mine["stops"]),
                     "Under 60 seconds", accent),
                    ("Rank", f'#{int(mine["rank"])}',
                     f"of {len(everyone)} constructors", accent),
                ])

                per_race = q("""
                    SELECT r.round, r.race_name,
                           ROUND(AVG(ps.pit_duration), 3) AS avg_seconds,
                           COUNT(*) AS stops
                    FROM PitStop ps
                    JOIN RaceResult rr ON rr.result_id = ps.result_id
                    JOIN Race r ON r.race_id = rr.race_id
                    WHERE rr.constructor_id = %s
                      AND r.year = %s
                      AND ps.pit_duration IS NOT NULL
                      AND ps.pit_duration < 60
                    GROUP BY r.round, r.race_name
                    ORDER BY r.round
                """, (cid, year))

                a, b = st.columns(2)

                with a:
                    st.subheader("Average stop by race")
                    chart = alt.Chart(per_race).mark_bar(
                        color=accent, cornerRadiusEnd=3
                    ).encode(
                        x=alt.X("round:O", title="Round"),
                        y=alt.Y("avg_seconds:Q", title="Seconds",
                                scale=alt.Scale(zero=False)),
                        tooltip=["race_name", "avg_seconds", "stops"]
                    )
                    show_chart(chart, 320)

                with b:
                    st.subheader("Compared with other constructors")

                    table = everyone[
                        ["rank", "constructor", "avg_seconds", "best_seconds", "stops"]
                    ].copy()
                    table["picked"] = (everyone["constructor_id"] == cid).map(
                        {True: "◀ selected", False: ""}
                    )

                    st.dataframe(
                        table,
                        hide_index=True,
                        column_config={
                            "avg_seconds": st.column_config.ProgressColumn(
                                "Avg stop (s)",
                                min_value=0,
                                max_value=float(table["avg_seconds"].max()),
                                format="%.3f",
                            ),
                            "best_seconds": "Best (s)",
                            "picked": "",
                        },
                    )

        else:

            options = q("""
                SELECT DISTINCT d.driver_id,
                       d.first_name || ' ' || d.last_name AS name
                FROM PitStop ps
                JOIN RaceResult rr ON rr.result_id = ps.result_id
                JOIN Race r ON r.race_id = rr.race_id
                JOIN Driver d ON d.driver_id = rr.driver_id
                WHERE r.year = %s
                  AND ps.pit_duration IS NOT NULL
                  AND ps.pit_duration < 60
                ORDER BY name
            """, (year,))

            if options.empty:

                st.info(f"No pit-stop data for {year}. Try another season "
                        "or finish loading pit stops.")

            else:

                name = st.selectbox(
                    "Driver",
                    options["name"].tolist(),
                    key="pit_driver"
                )
                did = int(options.loc[options["name"] == name,
                                      "driver_id"].iloc[0])

                stops_df = q("""
                    SELECT r.round, r.race_name, c.name AS team,
                           ps.stop_number, ps.lap, ps.pit_duration AS seconds
                    FROM PitStop ps
                    JOIN RaceResult rr ON rr.result_id = ps.result_id
                    JOIN Race r ON r.race_id = rr.race_id
                    JOIN Constructor c ON c.constructor_id = rr.constructor_id
                    WHERE rr.driver_id = %s
                      AND r.year = %s
                      AND ps.pit_duration IS NOT NULL
                      AND ps.pit_duration < 60
                    ORDER BY r.round, ps.stop_number
                """, (did, year))

                accent = team_color(stops_df["team"].iloc[-1])

                show_metrics([
                    ("Average pit stop", f'{stops_df["seconds"].mean():.3f} s',
                     f"{name}, {year}", accent),
                    ("Fastest stop", f'{stops_df["seconds"].min():.3f} s',
                     "Best of the season", accent),
                    ("Total stops", len(stops_df),
                     f'{stops_df["round"].nunique()} races', accent),
                ])

                per_race = (
                    stops_df.groupby(["round", "race_name"], as_index=False)
                    .agg(avg_seconds=("seconds", "mean"),
                         stops=("seconds", "count"))
                )

                st.subheader("Average stop by race")
                chart = alt.Chart(per_race).mark_bar(
                    color=accent, cornerRadiusEnd=3
                ).encode(
                    x=alt.X("round:O", title="Round"),
                    y=alt.Y("avg_seconds:Q", title="Seconds",
                            scale=alt.Scale(zero=False)),
                    tooltip=["race_name", "avg_seconds", "stops"]
                )
                show_chart(chart, 300)

                st.subheader("Every stop")
                st.dataframe(
                    stops_df[["round", "race_name", "stop_number",
                              "lap", "seconds"]],
                    hide_index=True
                )

    # --------------------------------------------------------
    # LAP TIMES
    # --------------------------------------------------------

    # --------------------------------------------------------
    # LAP TIMES
    # --------------------------------------------------------

    with t2:

        race_id, _ = race_picker(
            year,
            key="lap_race_picker"
        )

        if race_id is not None:

            codes = q("""
                SELECT d.code

                FROM RaceResult rr

                JOIN Driver d
                    ON d.driver_id = rr.driver_id

                WHERE rr.race_id = %s

                ORDER BY rr.finish_position NULLS LAST
            """, (race_id,))["code"].dropna().tolist()

            selected_codes = st.multiselect(
                "Drivers",
                codes,
                default=codes[:3],
                key="lap_driver_filter"
            )

            hide_slow = st.checkbox(
                "Hide unusually slow laps (safety car / pit in-out)",
                value=True
            )

            laps = q("""
                SELECT
                    lt.lap_number,
                    d.code AS driver,
                    lt.lap_time,
                    lt.tyre_compound AS tyre

                FROM LapTime lt

                JOIN RaceResult rr
                    ON rr.result_id = lt.result_id

                JOIN Driver d
                    ON d.driver_id = rr.driver_id

                WHERE
                    rr.race_id = %s
                    AND d.code = ANY(%s)
                    AND lt.lap_time IS NOT NULL

                ORDER BY lt.lap_number
            """, (race_id, selected_codes or [""]))

            if hide_slow and not laps.empty:

                laps = laps[
                    laps["lap_time"] < laps["lap_time"].min() * 1.12
                ]

            if laps.empty:

                st.info("No lap data for this selection.")

            else:

                chart = alt.Chart(laps).mark_line(
                    point=True
                ).encode(
                    x=alt.X("lap_number:Q", title="Lap"),
                    y=alt.Y(
                        "lap_time:Q",
                        title="Lap time (seconds)",
                        scale=alt.Scale(zero=False)
                    ),
                    color="driver:N",
                    tooltip=[
                        "driver",
                        "lap_number",
                        "lap_time",
                        "tyre"
                    ]
                )

                show_chart(chart, 380)

    # --------------------------------------------------------
    # CONSISTENCY
    # --------------------------------------------------------

    with t3:

        consistency = q("""
            SELECT
                d.code,
                d.last_name AS driver,

                ROUND(
                    STDDEV(
                        lt.lap_time / best.best_lap * 100 - 100
                    )::numeric,
                    3
                ) AS consistency_std,

                MIN(lt.lap_time) AS fastest_lap_s,
                COUNT(*) AS laps

            FROM LapTime lt

            JOIN RaceResult rr
                ON rr.result_id = lt.result_id

            JOIN race_best_lap best
                ON best.race_id = rr.race_id

            JOIN Race r
                ON r.race_id = rr.race_id

            JOIN Driver d
                ON d.driver_id = rr.driver_id

            WHERE
                r.year = %s
                AND lt.lap_time < best.best_lap * 1.07

            GROUP BY
                d.driver_id,
                d.code,
                d.last_name

            HAVING COUNT(*) > 200

            ORDER BY consistency_std

            LIMIT 15
        """, (year,))

        if consistency.empty:

            st.info("No lap consistency data is available.")

        else:

            st.dataframe(
                consistency,
                hide_index=True
            )
