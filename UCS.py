
import pandas as pd
import heapq
areas_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="areas")
fares_data = pd.read_excel("alexandria_new_data 1.xlsx", sheet_name="fares")


def build_graph(areas, fares):
    graph = {}

    for area in areas:
        graph[area] = []

    for index, row in fares.iterrows():
        start = row["from"]
        end = row["to"]
        mode = row["mode"]
        fare = row["fare"]

        graph[start].append(
            (end, float(fare), str(mode).strip().lower())
        )

        # Add reverse direction
        if (start, float(fare), str(mode).strip().lower()) not in graph[end]:
            graph[end].append(
                (start, float(fare), str(mode).strip().lower())
            )

    return graph


areas_name = areas_data["area"].tolist()
graph = build_graph(areas_name, fares_data)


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



# Test the UCS code
#start = "Abu Qir"
#goal = "Al Asafra"

#results = find_all_routes(start, goal)

#for result in results:
    print("\n", result["option"])
    print("Path:", result["path"])
    print("Modes:", result["modes"])
    print("Fares:", result["fares"])
    print("Total Cost:", result["cost"])