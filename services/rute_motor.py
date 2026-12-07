"""Pratinjau rute antar-area di jaringan jalan motor kampus UI Depok."""
from functools import lru_cache
import heapq
import json
from math import dist
from pathlib import Path


def path_svg(points):
    return "M" + " ".join(f"{x},{y}" for x, y in points)


@lru_cache(maxsize=1)
def kampus():
    data = json.loads(Path(__file__).with_name("jalan_ui.json").read_text())
    points = data["points"]
    graph = [[] for _ in points]
    roads = [path_svg(points[i] for i in sequence) for _, sequence in data["streets"]]
    # Segmen di dalam perimeter UI (OpenStreetMap way 401969868).
    for direction, sequence in data["campus_streets"]:
        for a, b in zip(sequence, sequence[1:]):
            length = dist(points[a], points[b])
            if direction != "-1":
                graph[a].append((b, length))
            if direction not in {"yes", "1", "true"}:
                graph[b].append((a, length))
    return dict(points=points, graph=graph, areas=data["areas"], roads=" ".join(roads),
                water=" ".join(path_svg(p) + "Z" for p in data["water"]),
                buildings=" ".join(path_svg(p) + "Z" for p in data["buildings"]))


def shortest_path(graph, start, end):
    costs = {start: 0}
    previous = {}
    queue = [(0, start)]
    while queue:
        cost, node = heapq.heappop(queue)
        if node == end:
            path = [end]
            while path[-1] != start:
                path.append(previous[path[-1]])
            return path[::-1]
        if cost > costs[node]:
            continue
        for nxt, length in graph[node]:
            total = cost + length
            if total < costs.get(nxt, float("inf")):
                costs[nxt] = total
                previous[nxt] = node
                heapq.heappush(queue, (total, nxt))
    return []


def preview(asal, tujuan, canteens=()):
    area = kampus()
    labels = []
    for name in dict.fromkeys([asal, tujuan]):
        if name in area["areas"]:
            code, node = area["areas"][name]
            labels.append((code, node))
    route = []
    if len(labels) == 2:
        ids = shortest_path(area["graph"], labels[0][1], labels[1][1])
        route = [area["points"][i] for i in ids]
    pins = [(code, *area["points"][i]) for code, i in labels]
    if not pins:
        for name in canteens:
            if name in area["areas"]:
                code, node = area["areas"][name]
                pins.append((code, *area["points"][node]))
    extent = route or [(x, y) for _, x, y in pins]
    xs, ys = zip(*(extent or [(300, 350), (1550, 1650)]))
    width = max(max(xs) - min(xs) + 200, 320)
    height = max(max(ys) - min(ys) + 140, 240)
    box = ((min(xs) + max(xs) - width)/2, (min(ys) + max(ys) - height)/2, width, height)
    scale = max(width / 500, height / 320)
    return dict(box=" ".join(map(str, box)), pins=pins, route=path_svg(route) if route else "",
                scale=scale, active=bool(labels))
