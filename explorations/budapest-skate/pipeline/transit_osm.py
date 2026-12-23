"""Reads what the transit steps need from OpenStreetMap: rails, streets, stops, platforms, masts, walls."""
import numpy as np
import osmium
from osmium.filter import KeyFilter

from common import OSM, to_local
from transit_base import cached

RAIL_VALUES = {"tram", "light_rail", "rail", "narrow_gauge", "subway", "funicular", "construction", "disused"}
ROAD_VALUES = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
               "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
               "living_street", "service", "pedestrian", "busway", "bus_guideway", "road", "construction"}
ROUTE_VALUES = {"tram", "light_rail", "trolleybus", "bus", "funicular", "subway"}


def _coords(way):
    lon = np.array([n.lon for n in way.nodes])
    lat = np.array([n.lat for n in way.nodes])
    return np.column_stack(to_local(lon, lat))


def _node_xy(node):
    return to_local(node.location.lon, node.location.lat)


def _ways(key, values):
    out = {}
    for w in osmium.FileProcessor(str(OSM), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(
            KeyFilter(key)):
        if w.is_way() and w.tags[key] in values and len(w.nodes) > 1:
            out[w.id] = dict(id=w.id, tags=dict(w.tags), nodes=np.array([n.ref for n in w.nodes], np.int64),
                             xy=_coords(w))
    return out


def _rail_nodes():
    """Tagged nodes that lie on or beside rails."""
    out = {}
    for n in osmium.FileProcessor(str(OSM), osmium.osm.NODE).with_filter(
            KeyFilter("railway", "power", "public_transport", "entrance")):
        t = dict(n.tags)
        if "railway" in t or t.get("power") in ("catenary_mast", "portal") or "public_transport" in t:
            out[n.id] = dict(id=n.id, tags=t, xy=_node_xy(n))
    return out


def _platforms():
    """Platforms as polygons or lines, and the roofs over them are left to the building step."""
    out = []
    keys = KeyFilter("railway", "public_transport")
    for a in osmium.FileProcessor(str(OSM)).with_areas(keys).with_filter(keys):
        t = a.tags
        if t.get("railway") != "platform" and t.get("public_transport") != "platform":
            continue
        if a.is_way() and not (a.is_closed() and t.get("area") != "no"):
            out.append(dict(id=f"w{a.id}", tags=dict(t), xy=_coords(a), area=False))
        elif a.is_area():
            for ring in a.outer_rings():
                lon = np.array([n.lon for n in ring])
                lat = np.array([n.lat for n in ring])
                out.append(dict(id=("w" if a.from_way() else "r") + str(a.orig_id()), tags=dict(t),
                                xy=np.column_stack(to_local(lon, lat)), area=True))
    return out


def _routes():
    out = []
    for r in osmium.FileProcessor(str(OSM), osmium.osm.RELATION).with_filter(KeyFilter("route")):
        if r.tags["route"] in ROUTE_VALUES:
            out.append(dict(id=r.id, tags=dict(r.tags), members=[(m.type, m.ref, m.role) for m in r.members]))
    return out


def _portals():
    out = {}
    for w in osmium.FileProcessor(str(OSM), osmium.osm.NODE | osmium.osm.WAY).with_locations().with_filter(
            KeyFilter("power")):
        if w.is_way() and w.tags["power"] in ("catenary_portal", "portal"):
            out[w.id] = dict(id=w.id, tags=dict(w.tags), xy=_coords(w))
    return out


def _walls():
    """Building outlines with a rough height, to find walls that can carry a span wire."""
    out = []
    keys = KeyFilter("building", "building:part")
    for a in osmium.FileProcessor(str(OSM)).with_areas(keys).with_filter(keys):
        if not a.is_area():
            continue
        t = a.tags
        if t.get("building") in ("roof", "no", "ruins", "kiosk"):
            continue
        height = _metres(t.get("height"))
        if height is None:
            levels = _metres(t.get("building:levels"))
            height = levels * 3.3 if levels is not None else None
        for ring in a.outer_rings():
            lon = np.array([n.lon for n in ring])
            lat = np.array([n.lat for n in ring])
            out.append((np.column_stack(to_local(lon, lat)), height, t.get("building", "part")))
    return out


def _metres(text):
    try:
        return float(text.replace("m", "").replace(",", ".").strip())
    except (AttributeError, ValueError):
        return None


def rails(force=False):
    """dict: ways, nodes, platforms, portals, routes."""
    return cached("osm_rail", lambda: dict(ways=_ways("railway", RAIL_VALUES), nodes=_rail_nodes(),
                                           platforms=_platforms(), portals=_portals(), routes=_routes()), force)


def roads(force=False):
    return cached("osm_road", lambda: _ways("highway", ROAD_VALUES), force)


def walls(force=False):
    return cached("osm_walls", _walls, force)


if __name__ == "__main__":
    r = rails(force=True)
    print({k: len(v) for k, v in r.items()}, len(roads(force=True)), "roads", len(walls(force=True)), "outlines")
