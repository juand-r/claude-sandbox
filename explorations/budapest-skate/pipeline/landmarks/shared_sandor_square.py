"""The ground between the door of Sandor Palace (160.5 m) and the upper station of the funicular (157.0 m): one surface, which sandor_palace.py lays; siklo_tunnel.py stays out of it.

Each of the two used to lead its own level back to the terrain without knowing of the other, and between them stood a dyke of grass 2 m high in front of the palace.
"""
import shapely
from shapely.geometry import Polygon

from kit.site import Site
from shared_palace import eased

PALACE = Site(-160.58, 7.64, 154.6)
DOOR, DOOR_ALT, DOOR_REACH = [(-22.4, -34.0), (4.2, -34.0), (4.2, -29.0), (-22.4, -29.0)], 160.5, 13.0      # level place before the door and the guards, in the frame of the palace
FORECOURT = [(-25.6, -47.0), (22.0, -47.0), (22.0, -29.0), (-25.6, -29.0)]                    # what the palace lays, in its frame
RAILWAY = Site(-78.45, -14.06, 74.0)
STATION, STATION_ALT, STATION_REACH = [(-25.5, 40.8), (17.5, 40.8), (17.5, 44.3), (7.0, 44.3), (7.0, 54.5), (-10.0, 54.5), (-10.0, 44.3), (-25.5, 44.3)], 157.0, 9.0         # in the frame of siklo_tunnel.py


def altitude(e, n):
    """Altitude of the ground with the level places of both and the slopes between them and the bare terrain."""
    (x, y), (u, v) = (map(float, s.to_local(e, n)) for s in (PALACE, RAILWAY))
    door = eased(Polygon(DOOR), DOOR_REACH, DOOR_ALT, float(PALACE.ground(x, y)) + PALACE.altitude(), x, y)
    return eased(Polygon(STATION), STATION_REACH, STATION_ALT, door, u, v)


def outline(site):
    """The forecourt in the frame of another model."""
    return [tuple(map(float, site.to_local(*PALACE.to_world(x, y)))) for x, y in FORECOURT]
