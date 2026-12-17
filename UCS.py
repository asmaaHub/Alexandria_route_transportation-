import math
import heapq
import pandas as pd

# Same as UCS.py, with two changes:
#   1. The "lines" sheet: a bus or microbus line with its stops.
#      You can ride between any two stops of the same line for the line's fare.
#   2. Taxi from any area to any area in one ride, with a fare from a formula.

# Taxi fare = TAXI_BASE + TAXI_PER_KM * km, rounded to the nearest 5 EGP.
# The two numbers come from the team's taxi rows in the "fares" sheet.
TAXI_BASE = 46
TAXI_PER_KM = 4.6

areas_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="areas")
fares_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="fares")
lines_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="lines")


def taxi_fare(area1, area2):
    # The sheet has a distance only for the trips written in it, but a taxi can go
    # between any two areas, so the distance is worked out from lat and lon:
    # 1 degree of lat is about 111 km, 1 degree of lon in Alexandria is about 95 km.
    # Times 1.3 because roads are not straight lines.
    row1 = areas_data[areas_data["area"] == area1].iloc[0]
    row2 = areas_data[areas_data["area"] == area2].iloc[0]

    km = math.hypot((row2["lat"] - row1["lat"]) * 111, (row2["lon"] - row1["lon"]) * 95) * 1.3

    fare = TAXI_BASE + TAXI_PER_KM * km
    return 5 * round(fare / 5)


def add_edge(graph, start, end, fare, mode):
    # Add the trip in both directions (skip it if it is already there)
    for a, b in [(start, end), (end, start)]:
        edge = (b, float(fare), mode)
        if edge not in graph[a]:
            graph[a].append(edge)


def build_graph(areas, fares, lines):
    graph = {}

    for area in areas:
        graph[area] = []

    # 1) Trips from the "fares" sheet. Taxi rows are skipped, taxi is added in step 3.
    for index, row in fares.iterrows():
        mode = str(row["mode"]).strip().lower()

        if mode != "taxi":
            add_edge(graph, row["from"], row["to"], row["fare"], mode)

    # 2) Lines: every two stops on the same line are connected with the line's fare
    for index, row in lines.iterrows():
        mode = str(row["mode"]).strip().lower()

        # "A, B, C" -> ["A", "B", "C"]
        stops = [stop.strip() for stop in row["stops"].split(",")]

        for i in range(len(stops)):
            for j in range(i + 1, len(stops)):
                add_edge(graph, stops[i], stops[j], row["fare"], mode)

    # 3) Taxi between every two areas
    for i in range(len(areas)):
        for j in range(i + 1, len(areas)):
            add_edge(graph, areas[i], areas[j], taxi_fare(areas[i], areas[j]), "taxi")

    return graph


areas_name = areas_data["area"].tolist()
graph = build_graph(areas_name, fares_data, lines_data)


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

    queue = [(0, start)]
    best_cost = {start: 0}
    parent = {}

    while queue:

        cost, node = heapq.heappop(queue)

        if cost != best_cost[node]:
            continue

        if node == goal:
            path = [goal]
            modes = []
            fares = []

            current = goal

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

        for neighbor, weight, mode in graph[node]:

            if mode_filter is not None and mode != mode_filter:
                continue

            new_cost = cost + weight

            if new_cost < best_cost.get(neighbor, float("inf")):
                best_cost[neighbor] = new_cost
                parent[neighbor] = (node, mode, weight)

                heapq.heappush(queue, (new_cost, neighbor))

    return None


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

    results.sort(
        key=lambda x: (
            x["cost"] is None,
            x["cost"] if x["cost"] is not None else float("inf")
        )
    )

    return results

