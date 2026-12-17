

import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
import requests


@st.cache_data
def get_road_points(start_point, end_point):
    # start_point and end_point are [lat, lon]
    url = (
        "https://router.project-osrm.org/route/v1/driving/"
        f"{start_point[1]},{start_point[0]};{end_point[1]},{end_point[0]}"
    )

    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "geojson"},
            timeout=10
        )
        data = response.json()
        coordinates = data["routes"][0]["geometry"]["coordinates"]

        # orms need lat, lon so we swap it 
        result =[]
        for lon , lat in coordinates :
            result.append([lat,lon])
        return result
        
       

    except Exception:
        # if orms not working draw straight line 
        return [start_point, end_point]

# Connect ui with ucs
from UCS_lines import find_all_routes


# set page settings
st.set_page_config(
    page_title="Alexandria Transportation",
    layout="wide"
)

# Main title
st.title("Alexandria Transportation Route Finder")
st.write("Find the cheapest transportation route between two areas in Alexandria.")


# read data from Excell
try:
    areas_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="areas")
    fares_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="fares")
except Exception as e:
    st.error(f"Error reading Excel file: {e}")
    st.stop()


# check if columns are correct
if not all(col in areas_data.columns for col in ["area", "lat", "lon"]):
    st.error("Areas sheet must contain: area, lat, lon")
    st.stop()

if not all(col in fares_data.columns for col in ["from", "to", "mode", "fare"]):
    st.error("Fares sheet must contain: from, to, mode, fare")
    st.stop()


# get all areas
areas = areas_data["area"].dropna().unique().tolist()

# choose starting point and destination
col1, col2 = st.columns(2)

with col1:
    start = st.selectbox("Choose Starting Area", areas)

with col2:
    destination = st.selectbox("Choose Destination", areas)


# find the cheapest route
if st.button("Find Cheapest Route"):

    if start == destination:
        st.warning("Please choose two different areas.")

    else:
        with st.spinner("Finding the best route..."):

            # get routes from ucs
            results = find_all_routes(start, destination)

            # save results
            st.session_state["results"] = results
            st.session_state["start"] = start
            st.session_state["destination"] = destination


# show the results
if (
    "results" in st.session_state
    and st.session_state["start"] == start
    and st.session_state["destination"] == destination
):

    results = st.session_state["results"]

    # get the cheapest route
    cheapest = next(
        (r for r in results if r["cost"] is not None),
        None
    )

    if cheapest is not None:

        st.subheader("Cheapest Route")

        # display route details
        st.write("**Path:**", " → ".join(cheapest["path"]))
        st.write("**Transportation:**", " → ".join(cheapest["modes"]))
        st.write("**Fares:**", cheapest["fares"])

        # show total cost
        st.success(f"Total Cost: {cheapest['cost']} EGP")

    else:
        st.warning("No route is available between these areas.")


    # compare all transportation options
    st.subheader("Compare Transportation Options")

    # Prepare comparison table
    table_data = []

    for result in results:

        if result["cost"] is not None:

            table_data.append({
                "Option": result["option"],
                "Path": " → ".join(result["path"]),
                "Transportation": " → ".join(result["modes"]),
                "Total Cost (EGP)": result["cost"]
            })

        else:

            table_data.append({
                "Option": result["option"],
                "Path": "No route available",
                "Transportation": "-",
                "Total Cost (EGP)": "-"
            })

    comparison_table = pd.DataFrame(table_data)

    st.dataframe(comparison_table, use_container_width=True)


    # create the map
    st.subheader("Routes Map")

    # set route colors
    route_colors = ["blue", "green", "red", "orange"]

    # get the map center
    center_lat = areas_data["lat"].mean()
    center_lon = areas_data["lon"].mean()

    route_map = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12
    )

    # draw each route
    for i, result in enumerate(results):

        if result["path"] is not None:

            # get area coordinates
            route_points = []

            for area in result["path"]:

                area_row = areas_data[areas_data["area"] == area]

                if not area_row.empty:
                    lat = area_row.iloc[0]["lat"]
                    lon = area_row.iloc[0]["lon"]

                    route_points.append([lat, lon])

            # create a new layer for each route
            if len(route_points) > 0:

                route_layer = folium.FeatureGroup(
                    name=result["option"]
                )

                # Draw the route on the map
                if len(route_points) > 1:

                    # get the real road for each part of the trip
                    road_points = []

                    for k in range(len(route_points) - 1):
                        leg = get_road_points(route_points[k], route_points[k + 1])
                        road_points.extend(leg)

                    folium.PolyLine(
                        road_points,
                        color=route_colors[i % len(route_colors)],
                        weight=4,
                        opacity=0.8
                    ).add_to(route_layer)

                # Add markers for areas
                for j, point in enumerate(route_points):

                    if j == 0:
                        marker_color = "green"
                        marker_text = "Start"

                    elif j == len(route_points) - 1:
                        marker_color = "red"
                        marker_text = "Destination"

                    else:
                        marker_color = "blue"
                        marker_text = "Intermediate Area"

                    folium.Marker(
                        location=point,
                        popup=f"{marker_text}: {result['path'][j]}",
                        tooltip=result["path"][j],
                        icon=folium.Icon(color=marker_color)
                    ).add_to(route_layer)

                route_layer.add_to(route_map)

    # Add layer control
    folium.LayerControl().add_to(route_map)

    # Show the map
    st_folium(route_map, width=900, height=550)

    st.caption("The map shows straight lines between areas, not actual road directions.")

