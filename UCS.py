
import pandas as pd
import heapq
import math


# read data from Excel
areas_data = pd.read_excel("alexandria_data_taxi_formula.xlsx", sheet_name="areas")
fares_data = pd.read_excel("alexandria_data_taxi_formula.xlsx", sheet_name="fares")
lines_data = pd.read_excel("alexandria_data_taxi_formula.xlsx", sheet_name="lines")


# taxi fare values
TAXI_BASE = 46
TAXI_PER_KM = 4.6


# clculate taxi fare between two areas
def taxi_fare(area1, area2):

    row1 = areas_data[
        areas_data["area"].astype(str).str.strip() == area1
    ].iloc[0]

    row2 = areas_data[
        areas_data["area"].astype(str).str.strip() == area2
    ].iloc[0]

    lat_distance = (row2["lat"] - row1["lat"]) * 111
    lon_distance = (row2["lon"] - row1["lon"]) * 95

    distance = math.hypot(lat_distance, lon_distance) * 1.3

    fare = TAXI_BASE + (TAXI_PER_KM * distance)

    return int(5 * round(fare / 5))


# add a connection between two areas
def add_edge(graph, start, end, fare, mode):

    start = str(start).strip()
    end = str(end).strip()
    mode = str(mode).strip().lower()

    if start not in graph or end not in graph:
        return

    fare = float(fare)

    # add the connection
    if (end, fare, mode) not in graph[start]:
        graph[start].append((end, fare, mode))

    # add the reverse connection
    if (start, fare, mode) not in graph[end]:
        graph[end].append((start, fare, mode))


# create the graph from Excel data
def build_graph(areas, fares, lines):

    graph = {}

    # create an empty list for each area
    for area in areas:
        graph[area] = []

    # read connections from fares sheet
    for index, row in fares.iterrows():

        start = row["from"]
        end = row["to"]
        mode = str(row["mode"]).strip().lower()
        fare = row["fare"]

        # taxi fare is calculated using the formula
        if mode == "taxi":
            continue

        # skip empty fares
        if pd.isna(fare):
            continue

        add_edge(graph, start, end, fare, mode)

    # read transportation lines
    for index, row in lines.iterrows():

        stops = str(row["stops"]).split(",")
        mode = str(row["mode"]).strip().lower()
        fare = row["fare"]

        # connect all stops in the same line
        for i in range(len(stops)):

            for j in range(i + 1, len(stops)):

                add_edge(
                    graph,
                    stops[i],
                    stops[j],
                    fare,
                    mode
                )

    # add taxi connections between all areas
    for i in range(len(areas)):

        for j in range(i + 1, len(areas)):

            start = areas[i]
            end = areas[j]

            fare = taxi_fare(start, end)

            add_edge(graph, start, end, fare, "taxi")

    return graph


# get all area names
areas_name = (
    areas_data["area"]
    .dropna()
    .astype(str)
    .str.strip()
    .tolist()
)


# build the graph
graph = build_graph(areas_name, fares_data, lines_data)


# ucs
def ucs(graph, start, goal, mode_filter=None):

    if start not in graph or goal not in graph:
        return None

    if start == goal:
        return {
            "path": [start],
            "modes": [],
            "fares": [],
            "cost": 0
        }

    # Store the cost and the current area
    queue = [(0, start)]

    best_cost = {start: 0}
    parent = {}

    while queue:

        cost, node = heapq.heappop(queue)

        # skip old results
        if cost != best_cost[node]:
            continue

        # check if we reached the destination
        if node == goal:

            path = [goal]
            modes = []
            fares = []

            current = goal

            # get the full path
            while current != start:

                previous, mode, fare = parent[current]

                modes.append(mode)
                fares.append(fare)
                path.append(previous)

                current = previous

            path.reverse()
            modes.reverse()
            fares.reverse()

            return {
                "path": path,
                "modes": modes,
                "fares": fares,
                "cost": cost
            }

        # check all connected areas
        for neighbor, weight, mode in graph[node]:

            # check the selected transportation mode
            if mode_filter is not None and mode != mode_filter:
                continue

            new_cost = cost + weight

            # update if we found a cheaper path
            if new_cost < best_cost.get(neighbor, float("inf")):

                best_cost[neighbor] = new_cost
                parent[neighbor] = (node, mode, weight)

                heapq.heappush(queue, (new_cost, neighbor))

    return None


# find the best routes for each transportation option
def find_all_routes(start, goal):

    options = [
        ("Cheapest (All modes)", None),
        ("Microbus only", "microbus"),
        ("Bus only", "bus"),
        ("Taxi only", "taxi")
    ]

    results = []

    for name, mode in options:

        result = ucs(graph, start, goal, mode)

        if result is not None:

            result["option"] = name
            results.append(result)

        else:

            results.append({
                "option": name,
                "path": None,
                "modes": None,
                "fares": None,
                "cost": None
            })

    # sort results by total cost
    results.sort(
        key=lambda x: (
            x["cost"] is None,
            x["cost"] if x["cost"] is not None else float("inf")
        )
    )

    return results


# Test the code
# start = "Abu Qir"
# goal = "Al Asafra"

# results = find_all_routes(start, goal)

# for result in results:
#     print(result)

