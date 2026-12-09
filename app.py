"""
Name:        Danivel Diroche
CS230:       Section 6
Data:        Inside Airbnb - Cambridge, MA (airbnb_camb_listings.csv, airbnb_camb_reviews.csv)
URL:         https://finproapp.streamlit.app/

Description:
    Cambridge Stay Finder is a trip planner for a visitor on a budget (for example,
    a family coming to tour Harvard or MIT). The user enters their room type,
    nightly budget, and how many nights they're staying, and the app answers:
      1. Which neighborhoods give me the best value for my trip?
      2. Which listings are close to the campus I'm visiting?
      3. Which of two neighborhoods is more popular with guests over the years?
    For fun, the user can also get a random "Surprise Me" pick and save favorites.
"""


import random              
import streamlit as st              
import pandas as pd                 
import matplotlib.pyplot as plt     
import pydeck as pdk                
from pathlib import Path             # built into Python, used to find the data folder

#[DEPLOY] Find the data folder next to app.py, no matter which folder the app is
# started from (my laptop's terminal or the Streamlit Cloud server).
DATA_FOLDER = Path(__file__).parent / "data"   # Path(__file__).parent = the folder app.py is in


    # Settings
#[DICT_DRIVEN] IDENTIFY & EXPLAIN (Skill #4)
# AI wrote two dictionaries that drive choices in the app, so I can add a campus
# or visitor type by adding one line here instead of changing page code.
# Example: user picks "MIT" -> CAMPUSES["MIT"] -> (42.3595, -71.0920) -> the map centers on MIT.

CAMPUSES = {"Harvard Yard": (42.3744, -71.1169),     # key = campus name, value = (latitude, longitude)
            "MIT": (42.3595, -71.0920),              # used on the Map page (see "CAMPUSES used here")
            "Kendall Square": (42.3625, -71.0862),
            "Central Square": (42.3653, -71.1037)}

VISITOR_TIPS = {"Family on a campus tour": "Entire homes give everyone space, and North Cambridge "  # key = visitor type
                                           "is quieter and often cheaper than Harvard Square.",     # value = the tip
                "Student visiting a friend": "A private room is the cheapest way in. Agassiz and "
                                             "The Port usually have the lowest prices.",
                "Parent at graduation": "Commencement week (late May) books up months early, "
                                        "so save your favorites and book soon."}  # used on the Home page


    # Chart functions 
#[REUSE_FUNC] IDENTIFY & EXPLAIN (Skill #3)
# AI wrote one function that draws the Best Value chart for all three choices
# (Average, Lowest, Highest) instead of three copies of the plotting code.
# Example: barchart(["Agassiz", "The Port"], [95, 120], "Average") -> Agassiz bar is gold, The Port bar is steelblue, y-axis says "Average Price per Night ($)".

def barchart(neighborhoods, prices, stat, color="steelblue"):   # color="steelblue" is the default parameter,
                                                                # so I only pass a color if I want a different one
    # The cheapest neighborhood (first bar) gets its own color so it stands out
    colors = ["gold" if i == 0 else color for i in range(len(neighborhoods))]  # first bar gold, the rest use color
    plt.figure(figsize=(8, 4))
    plt.bar(neighborhoods, prices, color=colors, edgecolor="black")
    plt.xlabel("Neighborhood")
    plt.ylabel(f"{stat} Price per Night ($)")                          # stat changes the label: "Average"/"Lowest"/"Highest"
    plt.title(f"{stat} Nightly Price by Neighborhood (best value in gold)")  # ...and the title
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    return plt                                                         # the page passes this to st.pyplot()


def linechart(counts1, name1, counts2, name2):
    plt.figure(figsize=(8, 4))
    plt.plot(counts1.index, counts1.values, color="crimson", marker="o", label=name1)
    plt.plot(counts2.index, counts2.values, color="navy", marker="s", label=name2)
    plt.xlabel("Year")
    plt.ylabel("Number of Guest Reviews")
    plt.title(f"Neighborhood Showdown: {name1} vs. {name2}")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    return plt


#[AI_REWRITE] REVISE / REWRITE
# BEFORE (the AI's code):
# def reviews_per_year(neighborhood, start, end):
#     ids = all_listings[all_listings["neighbourhood"] == neighborhood]["id"]   # does 2 things in 1 line
#     hood_reviews = reviews[reviews["listing_id"].isin(ids)]
#     years = pd.to_datetime(hood_reviews["date"]).dt.year
#     years = years[(years >= start) & (years <= end)]                          # uses the name "years" twice
#     return years.value_counts().sort_index()                                  # leaves out years with 0 reviews
#
# AFTER (my version, below): one step per line, each with its own name and comment.
# WHY it's better: easier to read and check, and it fixes a chart problem. The AI
# version left out years with 0 reviews, so the line jumped over them. Mine shows them as 0.
# Example: Agassiz, 2019-2021 -> AI version: {2019: 2, 2021: 1}, my version: {2019: 2, 2020: 0, 2021: 1}.

def reviews_per_year(neighborhood, start, end):
    hood_listings = all_listings[all_listings["neighbourhood"] == neighborhood]  # Step 1: rows for listings in this neighborhood
    hood_ids = hood_listings["id"]                                               # Step 2: just their id numbers
    hood_reviews = reviews[reviews["listing_id"].isin(hood_ids)]                 # Step 3: reviews written about those listings
    review_years = pd.to_datetime(hood_reviews["date"]).dt.year                  # Step 4: "2019-05-01" -> 2019
    years_in_range = review_years[(review_years >= start) & (review_years <= end)]  # Step 5: keep the user's year range
    counts = years_in_range.value_counts()                                       # Step 6: number of reviews per year
    counts = counts.reindex(range(start, end + 1), fill_value=0)                 # Step 7: every year in order, 0 if none
    return counts                                                                # e.g. {2019: 2, 2020: 0, 2021: 1}


    # Read the data
#[INPUT_CHECK] AUGMENT (Skill #1)
# BEFORE (original AI version):
# all_listings = pd.read_csv("data/airbnb_camb_listings.csv")   # crashed with a red traceback if missing
# reviews = pd.read_csv("data/airbnb_camb_reviews.csv")
#
# AFTER (my version, below): try / except here, plus if-checks on the Best Value
# and Showdown pages
# WHY: the user gets a plain message telling them what to fix instead of a crash.
# Example: data folder renamed to "Data" -> "Could not find the data files. ..."

try:                                                                     # try to open both files
    all_listings = pd.read_csv(DATA_FOLDER / "airbnb_camb_listings.csv") # file names must match exactly
    reviews = pd.read_csv(DATA_FOLDER / "airbnb_camb_reviews.csv")       # folder name must match exactly ("data", not "Data")
except FileNotFoundError:                                                # if a file is missing...
    st.error(f"Could not find the data files in {DATA_FOLDER}. Make sure the data folder "   # ...show a clear message
             "is next to app.py and the CSV names are spelled exactly right.")             # (it shows where it looked)
    st.stop()                                                            # ...and stop before any page uses the data

#[STR_CLEAN] IDENTIFY & EXPLAIN (extra credit)
# AI cleaned two messy text columns so names look the same everywhere in the app.
# Example: " maria LOPEZ " -> strip -> "maria LOPEZ" -> title -> "Maria Lopez"

all_listings["name"] = all_listings["name"].str.strip()                        # "  Sunny Room  " -> "Sunny Room"
all_listings["host_name"] = all_listings["host_name"].str.strip().str.title()  # remove spaces, then capitalize each word

# Listings without a price can't be used for price questions
missing_prices = all_listings["price"].isna().sum()
listings = all_listings[all_listings["price"].notna()]


    # Sidebar: plan your trip
st.sidebar.title(" Plan Your Trip")

pages = [" Home", " Best Value", " Map Campus",
         " Neighborhood Comparison", " Surprise Me", " My Favorites"]
page = st.sidebar.radio("Go to:", pages)

room_types = list(listings["room_type"].unique())
room = st.sidebar.selectbox("Room type:", room_types)
max_price = st.sidebar.slider("Highest price per night ($):", 50, 1000, 300)
nights = st.sidebar.number_input("How many nights are you staying?", 1, 30, 3)

# Keep listings that match the room, fit the budget, AND let you book that many nights
filtered = listings[(listings["room_type"] == room)
                    & (listings["price"] <= max_price)
                    & (listings["minimum_nights"] <= nights)].copy()
filtered["trip_total"] = filtered["price"] * nights

st.sidebar.write(f" {len(filtered)} listings fit your trip.")


    # Page: Home
if page == " Home":
    st.title(" CambridgeBNB: Find Your Stay")
    st.write("Visiting Harvard or MIT? Tell me about your trip in the sidebar, and I'll help "
             "you find an Airbnb that fits your budget.")

    visitor = st.radio("Who's visiting?", list(VISITOR_TIPS.keys()))  #[DICT_DRIVEN] VISITOR_TIPS used here: its keys become the buttons
    st.info("💡 Tip: " + VISITOR_TIPS[visitor])                        # the chosen key looks up its tip

    st.header("What you can find out")
    st.write(" **Best Value**: which neighborhoods are cheapest for your trip")
    st.write(" **Map Campus**: which listings are closest to where you're going")
    st.write(" **Neighborhood Comparison**: which of two neighborhoods guests love more")
    st.write(" **Surprise Me**: can't decide? Let the app pick for you")

    st.header("⚠️ Read")
    st.write(f"- {missing_prices} of the {len(all_listings)} listings have no price, "
             "so they are left out of the price results.")
    st.write(f"- Prices go from ${listings['price'].min():.0f} to ${listings['price'].max():.0f} "
             "a night, so a few luxury listings can pull averages up.")
    st.write("- Many listings require 28+ nights. The app only shows places you can book "
             "for the number of nights you entered.")
    st.write("- Prices don't include cleaning or service fees, and they change by date.")


    # Page: Best Value 
elif page == " Best Value":
    st.title(" Which neighborhood is the best value?")
    stat = st.radio("Compare by:", ["Average", "Lowest", "Highest"], horizontal=True)
    min_count = st.slider("Only show neighborhoods with at least this many listings:", 1, 10, 3)

    # Drop neighborhoods with too few listings, so one odd listing can't "win"
    counts = filtered["neighbourhood"].value_counts()
    big_enough = counts[counts >= min_count].index
    compare = filtered[filtered["neighbourhood"].isin(big_enough)]

    if len(compare) == 0:   #[INPUT_CHECK] (continued) nothing fits (e.g., $50 max for an entire home) -> explain what to change
        st.warning("No neighborhoods fit your trip. Try a higher price, fewer nights, "
                   "a different room type, or a lower minimum number of listings.")
    else:
        prices = compare.groupby("neighbourhood")["price"]
        if stat == "Average":
            data = prices.mean()
        elif stat == "Lowest":
            data = prices.min()
        else:
            data = prices.max()
        data = data.sort_values()

        best = data.index[0]
        st.success(f"🏆 Best value: **{best}** at ${data.iloc[0]:.0f} a night. "
                   f"Your {nights}-night trip there would cost about **${data.iloc[0] * nights:,.0f}**.")

        st.pyplot(barchart(data.index, data.values, stat))  #[REUSE_FUNC] barchart() used here; stat is whichever button
                                                            # the user picked, and no color is passed, so it uses the default

        table = pd.DataFrame({f"{stat} Price ($)": data.round(2),
                              f"{nights}-Night Trip ($)": (data * nights).round(2),
                              "Listings": counts[data.index]})
        st.table(table)
        st.write("Caution: prices are the host's listed nightly rate and don't include "
                 "cleaning or service fees.")


    # Page: Map Near Campus
elif page == " Map Campus":
    st.title(" What's near my campus?")
    campus = st.selectbox("Where are you visiting?", list(CAMPUSES.keys()))  #[DICT_DRIVEN] CAMPUSES used here: keys fill the dropdown
    lat, lon = CAMPUSES[campus]                                              # "MIT" -> lat 42.3595, lon -71.0920

    if len(filtered) == 0:
        st.warning("No listings to show. Change your trip in the sidebar.")
    else:
        # Color each listing by price: green = cheap, orange = middle, red = pricey
        colors = []
        for price in filtered["price"]:
            if price < 150:
                colors.append([0, 160, 0])
            elif price < 350:
                colors.append([255, 165, 0])
            else:
                colors.append([220, 0, 0])
        filtered["color"] = colors

        campus_df = pd.DataFrame([(campus, lat, lon)], columns=["name", "lat", "lon"])

        view_state = pdk.ViewState(latitude=lat, longitude=lon, zoom=14, pitch=40)  # map centers on the campus from CAMPUSES

        listing_layer = pdk.Layer("ScatterplotLayer",
                                  data=filtered,
                                  get_position="[longitude, latitude]",
                                  get_radius=30,
                                  get_color="color",
                                  pickable=True)

        campus_layer = pdk.Layer("ScatterplotLayer",
                                 data=campus_df,
                                 get_position="[lon, lat]",
                                 get_radius=150,
                                 get_color=[0, 0, 255, 120],
                                 pickable=True)

        label_layer = pdk.Layer("TextLayer",
                                data=campus_df,
                                get_position="[lon, lat]",
                                get_text="name",
                                get_size=18,
                                get_color=[0, 0, 0])

        tool_tip = {"html": "🏠 <b>{name}</b><br/>{neighbourhood}<br/>"
                            "${price} a night · ${trip_total} for your trip",
                    "style": {"backgroundColor": "steelblue", "color": "white"}}

        map = pdk.Deck(map_style=None,
                       initial_view_state=view_state,
                       layers=[listing_layer, campus_layer, label_layer],
                       tooltip=tool_tip)
        st.pydeck_chart(map)

        st.write(f"🟢 under $150 · 🟠 $150-$349 · 🔴 $350+ · 🔵 {campus}. "
                 "Hover over a dot to see the price for your whole trip.")


    # Page: Neighborhood Showdown 
elif page == " Neighborhood Comparison":
    st.title(" Neighborhood Comparison")
    st.write("Pick two neighborhoods and see which one guests have reviewed more over the years.")

    hoods = sorted(all_listings["neighbourhood"].unique())
    hood1 = st.selectbox("Neighborhood 1:", hoods, index=hoods.index("Mid-Cambridge"))
    hood2 = st.selectbox("Neighborhood 2:", hoods, index=hoods.index("East Cambridge"))
    start, end = st.slider("Years:", 2010, 2026, (2015, 2026))

    if hood1 == hood2:   #[INPUT_CHECK] (continued) same neighborhood twice (e.g., Mid-Cambridge vs. Mid-Cambridge)
        st.warning("Pick two different neighborhoods for a showdown!")   # -> ask for two different ones
    else:
        counts1 = reviews_per_year(hood1, start, end)   #[AI_REWRITE] my rewritten function used here
        counts2 = reviews_per_year(hood2, start, end)   # ...and again for the second neighborhood

        if counts1.sum() == 0 and counts2.sum() == 0:   # my version always lists every year (with 0s),
                                                        # so I check the total reviews, not the length
            st.warning("Neither neighborhood has reviews in those years.")
        else:
            st.pyplot(linechart(counts1, hood1, counts2, hood2))

            total1, total2 = counts1.sum(), counts2.sum()
            if total1 > total2:
                st.success(f"🏆 {hood1} wins with {total1:,} reviews vs. {total2:,}.")
            elif total2 > total1:
                st.success(f"🏆 {hood2} wins with {total2:,} reviews vs. {total1:,}.")
            else:
                st.info("It's a tie!")
            st.write("Caution: more reviews can just mean more listings, not happier guests. "
                     "2020 is low because of COVID-19, and 2026 only goes through September.")


    # Page: Surprise Me
elif page == " Surprise Me":
    st.title(" Can't decide? Let me pick!")

    if len(filtered) == 0:
        st.warning("No listings fit your trip, so there's nothing to pick from.")
    elif st.button(" Roll the dice"):
        pick = filtered.iloc[random.randint(0, len(filtered) - 1)]
        st.header(f" {pick['name']}")
        st.write(f" **Neighborhood:** {pick['neighbourhood']}")
        st.write(f" **Host:** {pick['host_name']}")
        st.write(f" **Price:** ${pick['price']:.0f} a night, "
                 f"${pick['trip_total']:,.0f} for {nights} nights")
        st.write(f" **Reviews:** {pick['number_of_reviews']}")
        if pick["number_of_reviews"] == 0:
            st.info("No reviews yet. It could be a hidden gem, or a gamble!")
        st.write("Don't like it? Roll again!")
    else:
        st.write(f"I'll pick one of the {len(filtered)} listings that fit your trip.")


    # Page: My Favorites
else:
    st.title(" My Favorites")

    if len(filtered) == 0:
        st.warning("No listings fit your trip. Change the sidebar to find places to save.")
    else:
        cheapest_first = filtered.sort_values("price")
        options = [f"{name} - ${price:.0f}/night"      # each label: name + price rounded to whole dollars
                   for name, price in zip(cheapest_first["name"], cheapest_first["price"])]  # zip pairs each name with its price
        pick = st.selectbox("Pick a listing (cheapest first):", options)  # the list becomes the dropdown choices
        note = st.text_input("Note (optional):", "")

        #[FILE_IO] IDENTIFY & EXPLAIN ( Skill #5 )
        # AI wrote this to save favorites in a text file and show them again.
        # Example: pick "Cozy Room - $120/night", note "  near MIT "
        #   -> file gets "Cozy Room - $120/night (near MIT)" -> shown under "Saved listings"
        if st.button(" Save to favorites"):
            line = pick                                   # start with the dropdown label
            if note.strip() != "":                        # if the user typed a note (ignoring spaces)...
                line = f"{pick} ({note.strip()})"         # ...add it in parentheses
            with open(DATA_FOLDER / "favorites.txt", "a") as file: # "a" = append: adds a line, keeps old ones ("w" would erase them)
                file.write(line + "\n")                   # "\n" puts each favorite on its own line
            st.success("Saved!")
            st.balloons()

    st.header("Saved listings")
    try:
        with open(DATA_FOLDER / "favorites.txt", "r") as file:     # "r" = read the same file back
            saved = file.readlines()                      # one string per saved line
        for line in saved:
            st.write(" " + line.strip())                  # strip() removes the "\n" before showing it
    except FileNotFoundError:                             # nothing saved yet, so the file doesn't exist
        st.write("Nothing saved yet.")                    # show a message instead of crashing