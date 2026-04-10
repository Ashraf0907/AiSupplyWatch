import math
from typing import Dict, List, Optional, Tuple

import requests


SUPPORTED_CITY_COORDS = {
    "Chennai": (13.0827, 80.2707),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Bangalore": (12.9716, 77.5946),
    "Hyderabad": (17.3850, 78.4867),
    "Kolkata": (22.5726, 88.3639),
    "Pune": (18.5204, 73.8567),
    "Ahmedabad": (23.0225, 72.5714),
}

LOGISTICS_HUBS = {
    "chennai_port": {"id": "chennai_port", "name": "Chennai Port Hub", "city": "Chennai", "lat": 13.1067, "lon": 80.2933, "type": "Port"},
    "mumbai_port": {"id": "mumbai_port", "name": "Mumbai Port Hub", "city": "Mumbai", "lat": 18.9497, "lon": 72.8405, "type": "Port"},
    "delhi_icd": {"id": "delhi_icd", "name": "Delhi ICD Hub", "city": "Delhi", "lat": 28.5129, "lon": 77.3018, "type": "Inland Depot"},
    "bengaluru_park": {"id": "bengaluru_park", "name": "Bengaluru Logistics Park", "city": "Bangalore", "lat": 13.1986, "lon": 77.7066, "type": "Logistics Park"},
    "hyderabad_hub": {"id": "hyderabad_hub", "name": "Hyderabad Pharma Hub", "city": "Hyderabad", "lat": 17.4474, "lon": 78.3762, "type": "Industrial Hub"},
    "kolkata_dock": {"id": "kolkata_dock", "name": "Kolkata Dock Hub", "city": "Kolkata", "lat": 22.5401, "lon": 88.2945, "type": "Port"},
    "pune_chakan": {"id": "pune_chakan", "name": "Pune Chakan Hub", "city": "Pune", "lat": 18.7600, "lon": 73.8637, "type": "Industrial Cluster"},
    "ahmedabad_sanand": {"id": "ahmedabad_sanand", "name": "Ahmedabad Sanand Hub", "city": "Ahmedabad", "lat": 22.9917, "lon": 72.3847, "type": "Industrial Hub"},
}

WAYPOINTS = {
    "Vijayawada": (16.5062, 80.6480),
    "Nagpur": (21.1458, 79.0882),
    "Visakhapatnam": (17.6868, 83.2185),
    "Surat": (21.1702, 72.8311),
    "Jaipur": (26.9124, 75.7873),
    "Raipur": (21.2514, 81.6296),
    "Bhopal": (23.2599, 77.4126),
    "Coimbatore": (11.0168, 76.9558),
    "Mysuru": (12.2958, 76.6394),
    "Nashik": (19.9975, 73.7898),
}


class RouteService:
    def __init__(self, risk_engine):
        self.risk_engine = risk_engine
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "SupplyWatch/1.0 (route-optimizer)"})

    def optimize_route(self, source, weather_service, traffic_service, news_service, hub_id: Optional[str] = None):
        source_info = self._resolve_location(source)
        city_risks = {
            city: self._get_city_risk(city, weather_service, traffic_service, news_service)
            for city in SUPPORTED_CITY_COORDS
        }

        candidate_hubs = self._select_candidate_hubs(source_info)
        hub_results = []
        detailed_routes = {}
        failed_hubs = []

        for current_hub_id, hub in candidate_hubs:
            try:
                osrm_routes = self._fetch_osrm_routes(source_info, hub)
                if not osrm_routes:
                    failed_hubs.append(hub["name"])
                    continue
                scored_routes = [self._score_osrm_route(item, source_info, hub, city_risks) for item in osrm_routes]
                recommended, alternatives = self._pick_route_variants(scored_routes)
                detailed_routes[current_hub_id] = {
                    "hub": hub,
                    "recommended_route": recommended,
                    "alternative_routes": alternatives,
                }
                hub_results.append({
                    "hub_id": current_hub_id,
                    "hub_name": hub["name"],
                    "hub_city": hub["city"],
                    "hub_type": hub["type"],
                    "distance_km": recommended["distance_km"],
                    "duration_min": recommended["duration_min"],
                    "avg_risk": recommended["avg_risk"],
                    "decision_score": recommended["decision_score"],
                    "risk_level": recommended["risk_level"],
                    "top_risk_zones": recommended["top_risk_zones"],
                })
            except Exception:
                failed_hubs.append(hub["name"])

        if not hub_results:
            raise ValueError("Unable to fetch road routes right now. Check your internet connection and try again.")

        hub_results.sort(key=lambda item: (item["decision_score"], item["duration_min"], item["distance_km"]))
        selected_hub_id = hub_id if hub_id in detailed_routes else hub_results[0]["hub_id"]
        selected = detailed_routes[selected_hub_id]

        return {
            "source_resolved": source_info,
            "destination_mode": "logistics_hubs",
            "selected_hub": selected["hub"],
            "hubs": hub_results,
            "recommended_route": selected["recommended_route"],
            "alternative_routes": selected["alternative_routes"],
            "approximation_note": "Routes use road geometry from a public routing service. Distinct alternatives are created from OSRM choices plus corridor waypoints when needed, then ranked by risk and travel cost.",
            "map_center": {
                "lat": round((source_info["lat"] + selected["hub"]["lat"]) / 2, 6),
                "lon": round((source_info["lon"] + selected["hub"]["lon"]) / 2, 6),
            },
            "meta": {
                "candidate_hub_count": len(candidate_hubs),
                "routed_hub_count": len(hub_results),
                "failed_hubs": failed_hubs,
            },
        }

    def _select_candidate_hubs(self, source_info) -> List[Tuple[str, Dict]]:
        ranked = []
        for hub_id, hub in LOGISTICS_HUBS.items():
            crow_km = self._haversine_km(source_info["lat"], source_info["lon"], hub["lat"], hub["lon"])
            ranked.append((hub_id, hub, crow_km))
        ranked.sort(key=lambda item: item[2])

        nearest = ranked[:5]
        extras = []
        seen_cities = {hub["city"] for _, hub, _ in nearest}
        for item in ranked[5:]:
            if item[1]["city"] not in seen_cities:
                extras.append(item)
                seen_cities.add(item[1]["city"])
            if len(nearest) + len(extras) >= 6:
                break
        chosen = nearest + extras
        return [(hub_id, hub) for hub_id, hub, _ in chosen]

    def _resolve_location(self, query: str):
        cleaned = (query or "").strip()
        if not cleaned:
            raise ValueError("Enter a start location")

        coord = self._parse_coordinates(cleaned)
        if coord:
            lat, lon = coord
            label = f"{lat:.5f}, {lon:.5f}"
            return {
                "query": cleaned,
                "display_name": label,
                "short_name": label,
                "lat": lat,
                "lon": lon,
                "resolved_by": "coordinates",
            }

        direct_city = self._match_supported_city(cleaned)
        if direct_city:
            lat, lon = SUPPORTED_CITY_COORDS[direct_city]
            return {
                "query": cleaned,
                "display_name": direct_city,
                "short_name": direct_city,
                "lat": lat,
                "lon": lon,
                "resolved_by": "supported_city",
            }

        params = {"q": cleaned, "format": "jsonv2", "limit": 1, "countrycodes": "in"}
        response = self.session.get("https://nominatim.openstreetmap.org/search", params=params, timeout=20)
        response.raise_for_status()
        payload = response.json()
        if not payload:
            raise ValueError("Could not resolve that start location. Try a clearer address or landmark.")
        best = payload[0]
        display_name = best.get("display_name", cleaned)
        return {
            "query": cleaned,
            "display_name": display_name,
            "short_name": self._short_location_name(display_name, cleaned),
            "lat": float(best["lat"]),
            "lon": float(best["lon"]),
            "resolved_by": "geocoded",
        }

    def _fetch_osrm_routes(self, source_info, hub):
        direct_routes = self._request_osrm_routes([(source_info["lon"], source_info["lat"]), (hub["lon"], hub["lat"])], alternatives=True)
        combined = []
        seen = set()
        for route in direct_routes:
            if self._is_route_unique(route, combined, min_divergence_km=18):
                route["route_source"] = "osrm_direct"
                route["via_label"] = None
                combined.append(route)
                seen.add(self._route_signature(route))

        for waypoint_name, waypoint in self._candidate_waypoints(source_info, hub):
            if len(combined) >= 4:
                break
            try:
                route_list = self._request_osrm_routes(
                    [(source_info["lon"], source_info["lat"]), (waypoint[1], waypoint[0]), (hub["lon"], hub["lat"])],
                    alternatives=False,
                )
            except Exception:
                continue
            for route in route_list:
                sig = self._route_signature(route)
                if sig in seen:
                    continue
                if route.get("distance", 0) > max(220000, (combined[0]["distance"] if combined else route.get("distance", 0)) * 1.45):
                    continue
                if not self._is_route_unique(route, combined, min_divergence_km=28):
                    continue
                route["route_source"] = "waypoint"
                route["via_label"] = waypoint_name
                combined.append(route)
                seen.add(sig)
                break

        combined.sort(key=lambda item: (item.get("duration", 0), item.get("distance", 0)))
        return combined[:3]

    def _request_osrm_routes(self, points, alternatives=True):
        coord_string = ";".join(f"{lon},{lat}" for lon, lat in points)
        params = {
            "alternatives": "true" if alternatives and len(points) == 2 else "false",
            "overview": "full",
            "geometries": "geojson",
            "steps": "false",
            "annotations": "false",
            "continue_straight": "default",
        }
        response = self.session.get(f"https://router.project-osrm.org/route/v1/driving/{coord_string}", params=params, timeout=25)
        response.raise_for_status()
        data = response.json()
        if data.get("code") != "Ok":
            raise ValueError("Routing service did not return a valid road route")
        return data.get("routes", [])

    def _candidate_waypoints(self, source_info, hub):
        items = []
        base_distance = self._haversine_km(source_info["lat"], source_info["lon"], hub["lat"], hub["lon"])
        for name, (lat, lon) in {**SUPPORTED_CITY_COORDS, **WAYPOINTS}.items():
            if name == hub["city"]:
                continue
            start_d = self._haversine_km(source_info["lat"], source_info["lon"], lat, lon)
            end_d = self._haversine_km(lat, lon, hub["lat"], hub["lon"])
            if start_d < 70 or end_d < 70:
                continue
            detour_ratio = (start_d + end_d) / max(base_distance, 1)
            if detour_ratio > 1.45:
                continue
            lateral = self._cross_track_km(source_info["lat"], source_info["lon"], hub["lat"], hub["lon"], lat, lon)
            if lateral < 18 or lateral > 260:
                continue
            midpoint_bias = abs((start_d / max(base_distance, 1)) - 0.5)
            score = lateral * 0.55 + (1.45 - detour_ratio) * 100 - midpoint_bias * 35
            items.append((score, name, (lat, lon)))
        items.sort(reverse=True)
        return [(name, coords) for score, name, coords in items[:5]]

    def _is_route_unique(self, candidate, existing_routes, min_divergence_km=20):
        cand_geom = self._geometry_latlon(candidate)
        for route in existing_routes:
            base_geom = self._geometry_latlon(route)
            if self._route_divergence_km(cand_geom, base_geom) < min_divergence_km:
                return False
        return True

    def _route_signature(self, route):
        geom = self._geometry_latlon(route)
        sampled = self._sample_geometry(geom, target_points=10)
        return tuple((round(lat, 2), round(lon, 2)) for lat, lon in sampled)

    def _geometry_latlon(self, route):
        return [[lat, lon] for lon, lat in route["geometry"]["coordinates"]]

    def _route_divergence_km(self, geom_a, geom_b):
        sample_a = self._sample_geometry(geom_a, target_points=8)
        sample_b = self._sample_geometry(geom_b, target_points=8)
        compared = min(len(sample_a), len(sample_b))
        if compared <= 1:
            return 0
        total = 0
        for idx in range(compared):
            lat_a, lon_a = sample_a[idx]
            lat_b, lon_b = sample_b[idx]
            total += self._haversine_km(lat_a, lon_a, lat_b, lon_b)
        return total / compared

    def _score_osrm_route(self, route, source_info, hub, city_risks):
        geometry = self._geometry_latlon(route)
        segment_details = self._build_segment_details(geometry, city_risks, hub)
        weighted_risk = self._weighted_average_risk(segment_details)
        duration_min = round(route["duration"] / 60)
        distance_km = round(route["distance"] / 1000, 1)
        waypoint_penalty = 3 if route.get("via_label") else 0
        decision_score = round(distance_km * 0.52 + duration_min * 0.36 + weighted_risk * 2.55 + waypoint_penalty, 1)
        top_zones = [seg["zone"] for seg in sorted(segment_details, key=lambda item: (-item["risk_score"], -item["distance_km"]))[:3]]
        dominant = ", ".join(dict.fromkeys(top_zones)) if top_zones else hub["city"]
        via_text = f" via {route['via_label']}" if route.get("via_label") else ""
        return {
            "strategy": "Balanced",
            "distance_km": distance_km,
            "duration_min": duration_min,
            "avg_risk": weighted_risk,
            "risk_level": self._score_level(weighted_risk),
            "decision_score": decision_score,
            "summary": f"Road route from {source_info['short_name']} to {hub['name']}{via_text}. Highest monitored exposure is near {dominant}.",
            "geometry": geometry,
            "segment_details": segment_details,
            "top_risk_zones": list(dict.fromkeys(top_zones))[:3],
            "source_label": source_info["short_name"],
            "destination_label": hub["name"],
            "via_label": route.get("via_label"),
            "route_source": route.get("route_source", "osrm_direct"),
        }

    def _pick_route_variants(self, scored_routes):
        distinct = []
        for route in sorted(scored_routes, key=lambda item: (item["decision_score"], item["duration_min"], item["distance_km"])):
            if all(self._route_divergence_km(route["geometry"], prev["geometry"]) >= 20 for prev in distinct):
                distinct.append(route)
        if not distinct:
            distinct = list(scored_routes)

        picks = []
        used = set()
        ranked_options = [
            ("Recommended", sorted(distinct, key=lambda item: (item["decision_score"], item["avg_risk"], item["duration_min"]))),
            ("Fastest", sorted(distinct, key=lambda item: (item["duration_min"], item["distance_km"], item["decision_score"]))),
            ("Safest", sorted(distinct, key=lambda item: (item["avg_risk"], item["decision_score"], item["duration_min"]))),
        ]

        for label, options in ranked_options:
            chosen = None
            for option in options:
                key = self._display_route_key(option)
                if key not in used:
                    chosen = dict(option)
                    used.add(key)
                    break
            if chosen is None:
                chosen = dict(options[0])
            chosen["strategy"] = label
            picks.append(chosen)

        if len({self._display_route_key(item) for item in picks}) == 1 and len(distinct) > 1:
            picks[1] = dict(distinct[min(1, len(distinct) - 1)])
            picks[1]["strategy"] = "Alternative"
            if len(distinct) > 2:
                picks[2] = dict(distinct[2])
                picks[2]["strategy"] = "Low-Risk Alternative"

        recommended = picks[0]
        alternatives = picks[1:]
        return recommended, alternatives

    def _display_route_key(self, route):
        return (route["distance_km"], route["duration_min"], route.get("via_label"), tuple((round(p[0], 2), round(p[1], 2)) for p in self._sample_geometry(route["geometry"], target_points=8)))

    def _build_segment_details(self, geometry: List[List[float]], city_risks: Dict[str, Dict], hub: Dict):
        if len(geometry) < 2:
            risk = city_risks[hub["city"]]["score"]
            return [{
                "label": f"Approaching {hub['name']}",
                "zone": hub["city"],
                "distance_km": 0,
                "risk_score": risk,
                "risk_level": self._score_level(risk),
                "context": f"Final approach into {hub['name']}",
            }]

        sampled = self._sample_geometry(geometry, target_points=9)
        segments = []
        for idx in range(len(sampled) - 1):
            a = sampled[idx]
            b = sampled[idx + 1]
            mid_lat = (a[0] + b[0]) / 2
            mid_lon = (a[1] + b[1]) / 2
            nearest_city, nearest_dist = self._nearest_city(mid_lat, mid_lon)
            distance_km = round(self._haversine_km(a[0], a[1], b[0], b[1]), 1)
            city_score = city_risks[nearest_city]["score"]
            city_level = city_risks[nearest_city]["level"]
            proximity_penalty = 0
            if nearest_dist < 40:
                proximity_penalty = 6
            elif nearest_dist < 90:
                proximity_penalty = 3
            hub_bias = 5 if nearest_city == hub["city"] else 0
            risk_score = min(100, round(city_score + proximity_penalty + hub_bias))
            segments.append({
                "label": f"Segment {idx + 1}",
                "zone": nearest_city,
                "distance_km": distance_km,
                "risk_score": risk_score,
                "risk_level": self._score_level(risk_score),
                "context": f"Near {nearest_city} corridor · city risk {city_level}",
            })

        merged = []
        for seg in segments:
            if merged and merged[-1]["zone"] == seg["zone"] and merged[-1]["risk_level"] == seg["risk_level"]:
                merged[-1]["distance_km"] = round(merged[-1]["distance_km"] + seg["distance_km"], 1)
                merged[-1]["risk_score"] = round((merged[-1]["risk_score"] + seg["risk_score"]) / 2)
                merged[-1]["context"] = f"Passing through {seg['zone']} corridor"
            else:
                merged.append(seg)

        return merged[:6]

    def _sample_geometry(self, geometry: List[List[float]], target_points: int = 9) -> List[List[float]]:
        if len(geometry) <= target_points:
            return geometry
        step = max(1, len(geometry) // (target_points - 1))
        sampled = geometry[::step]
        if sampled[-1] != geometry[-1]:
            sampled.append(geometry[-1])
        return sampled

    def _weighted_average_risk(self, segment_details: List[Dict]) -> int:
        if not segment_details:
            return 0
        total_distance = sum(max(seg.get("distance_km", 0.1), 0.1) for seg in segment_details)
        if total_distance <= 0:
            return round(sum(seg.get("risk_score", 0) for seg in segment_details) / len(segment_details))
        weighted = sum(seg.get("risk_score", 0) * max(seg.get("distance_km", 0.1), 0.1) for seg in segment_details)
        return round(weighted / total_distance)

    def _get_city_risk(self, city, weather_service, traffic_service, news_service):
        weather_data = weather_service.get_weather(city)
        traffic_data = traffic_service.get_traffic(city)
        news_data = news_service.get_news(city)
        result = self.risk_engine.compute_risk(city, weather_data, traffic_data, news_data)
        return {"score": result["score"], "level": result["level"]}

    def _score_level(self, score):
        if score >= 65:
            return "High"
        if score >= 40:
            return "Medium"
        return "Low"

    def _match_supported_city(self, query: str) -> Optional[str]:
        query_norm = (query or "").strip().lower()
        aliases = {
            "bengaluru": "Bangalore",
            "bangalore": "Bangalore",
            "new delhi": "Delhi",
            "delhi ncr": "Delhi",
            "bombay": "Mumbai",
            "calcutta": "Kolkata",
            "madras": "Chennai",
        }
        if query_norm in aliases:
            return aliases[query_norm]
        for city in SUPPORTED_CITY_COORDS:
            if query_norm == city.lower():
                return city
        return None

    def _parse_coordinates(self, query: str) -> Optional[Tuple[float, float]]:
        try:
            parts = [p.strip() for p in query.split(",")]
            if len(parts) != 2:
                return None
            lat = float(parts[0])
            lon = float(parts[1])
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return lat, lon
            return None
        except Exception:
            return None

    def _short_location_name(self, display_name: str, fallback: str) -> str:
        pieces = [p.strip() for p in (display_name or fallback).split(",") if p.strip()]
        if not pieces:
            return fallback
        short = pieces[0]
        if len(pieces) > 1 and len(short) < 16:
            short = f"{short}, {pieces[1]}"
        return short[:48]

    def _nearest_city(self, lat: float, lon: float) -> Tuple[str, float]:
        nearest_city = None
        nearest_dist = float("inf")
        for city, (city_lat, city_lon) in SUPPORTED_CITY_COORDS.items():
            dist = self._haversine_km(lat, lon, city_lat, city_lon)
            if dist < nearest_dist:
                nearest_city = city
                nearest_dist = dist
        return nearest_city, nearest_dist

    def _haversine_km(self, lat1, lon1, lat2, lon2):
        r = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
        return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def _initial_bearing(self, lat1, lon1, lat2, lon2):
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dlambda = math.radians(lon2 - lon1)
        y = math.sin(dlambda) * math.cos(phi2)
        x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
        return math.atan2(y, x)

    def _cross_track_km(self, start_lat, start_lon, end_lat, end_lon, point_lat, point_lon):
        r = 6371.0
        d13 = self._haversine_km(start_lat, start_lon, point_lat, point_lon) / r
        if d13 == 0:
            return 0
        theta13 = self._initial_bearing(start_lat, start_lon, point_lat, point_lon)
        theta12 = self._initial_bearing(start_lat, start_lon, end_lat, end_lon)
        return abs(math.asin(min(1, max(-1, math.sin(d13) * math.sin(theta13 - theta12)))) * r)
