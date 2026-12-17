
import pandas as pd
import folium
import requests
import streamlit as st
from streamlit_folium import st_folium

from UCS import find_all_routes


# get road points
@st.cache_data
def get_road_points(start_point, end_point):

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

        response.raise_for_status()

        data = response.json()
        coordinates = data["routes"][0]["geometry"]["coordinates"]

        # change coordinates to lat, lon
        result = []

        for lon, lat in coordinates:
            result.append([lat, lon])

        return result

    except Exception:
        # draw a straight line if OSRM is not working
        return [start_point, end_point]


# set page settings
st.set_page_config(
    page_title="Alexandria Transportation",
    layout="wide"
)


# main title
st.title("Alexandria Transportation Route Finder")

st.write(
    "Find and compare transportation routes between two areas in Alexandria."
)


# read data from Excel
try:
    areas_data = pd.read_excel(
        "alexandria_data_taxi_formula.xlsx",
        sheet_name="areas"
    )

    fares_data = pd.read_excel(
        "alexandria_data_taxi_formula.xlsx",
        sheet_name="fares"
    )

except Exception as e:
    st.error(f"Error reading Excel file: {e}")
    st.stop()


# check columns
if not all(col in areas_data.columns for col in ["area", "lat", "lon"]):
    st.error("Areas sheet must contain: area, lat, lon")
    st.stop()

if not all(col in fares_data.columns for col in ["from", "to", "mode", "fare"]):
    st.error("Fares sheet must contain: from, to, mode, fare")
    st.stop()


# get all areas
areas = sorted(
    areas_data["area"]
    .dropna()
    .astype(str)
    .str.strip()
    .unique()
    .tolist()
)

if len(areas) < 2:
    st.error("At least two areas are required.")
    st.stop()


# choose starting area and destination
col1, col2 = st.columns(2)

with col1:
    start = st.selectbox("Choose Starting Area", areas)

with col2:
    destination = st.selectbox(
        "Choose Destination",
        areas,
        index=1
    )


# find routes
if st.button("Find Cheapest Route"):

    if start == destination:
        st.warning("Please choose two different areas.")
        st.session_state.pop("results", None)

    else:
        with st.spinner("Finding the best routes..."):

            # get results from UCS
            results = find_all_routes(start, destination)

            # save results
            st.session_state["results"] = results
            st.session_state["start"] = start
            st.session_state["destination"] = destination


# show results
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

        # show route details
        st.write("**Path:**", " → ".join(cheapest["path"]))

        st.write(
            "**Transportation:**",
            " → ".join(cheapest["modes"])
        )

        st.write("**Fares (EGP):**", cheapest["fares"])

        st.success(f"Total Cost: {cheapest['cost']} EGP")

    else:
        st.warning("No route is available between these areas.")


    # compare transportation options
    st.subheader("Compare Transportation Options")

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

    # create comparison table
    comparison_table = pd.DataFrame(table_data)

    st.dataframe(
        comparison_table,
        use_container_width=True,
        hide_index=True
    )


    # create the map
    available_results = [
        result for result in results
        if result["cost"] is not None
    ]

    if available_results:

        st.subheader("Routes Map")

        # get route colors
        route_colors = ["blue", "green", "red", "orange"]

        # get map center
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

                    area_row = areas_data[
                        areas_data["area"].astype(str).str.strip() == area
                    ]

                    if not area_row.empty:

                        lat = float(area_row.iloc[0]["lat"])
                        lon = float(area_row.iloc[0]["lon"])

                        route_points.append([lat, lon])

                # create a layer for each route
                if len(route_points) > 0:

                    route_layer = folium.FeatureGroup(
                        name=result["option"]
                    )

                    # draw the road route
                    if len(route_points) > 1:

                        road_points = []

                        for k in range(len(route_points) - 1):

                            leg = get_road_points(
                                route_points[k],
                                route_points[k + 1]
                            )

                            # add road points
                            if road_points and road_points[-1] == leg[0]:
                                road_points.extend(leg[1:])
                            else:
                                road_points.extend(leg)

                        folium.PolyLine(
                            road_points,
                            color=route_colors[i % len(route_colors)],
                            weight=4,
                            opacity=0.8,
                            tooltip=f"{result['option']} - {result['cost']} EGP"
                        ).add_to(route_layer)

                    # add markers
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

        # add layer control
        folium.LayerControl().add_to(route_map)

        # show the map
        st_folium(
            route_map,
            width=900,
            height=550
        )

        st.caption(
            "Road paths are provided by OSRM when available. "
            "If OSRM is unavailable, the map uses straight lines."
        )

