
import pandas as pd
import numpy as np
from math import radians, sin, cos, sqrt, atan2

# Load datasets
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

places = pd.read_csv(
    os.path.join(BASE_DIR, 'data', 'places_final.csv'))
hotels = pd.read_csv(
    os.path.join(BASE_DIR, 'data', 'hotels_final.csv'))

# City coordinates lookup
city_coords = hotels.groupby('city').agg({
    'latitude': 'mean',
    'longitude': 'mean'
}).reset_index()
city_coords.columns = ['city', 'lat', 'lon']

def haversine(lat1, lon1, lat2, lon2):
    R = 6371
    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c

def recommend_places(zone=None, significance=None,
                     entry_type=None, trip_type=None,
                     top_n=5):
    filtered = places.copy()
    if zone:
        filtered = filtered[
            filtered["Zone"].str.lower() == zone.lower()]
    if significance:
        filtered = filtered[
            filtered["Significance_Group"].str.lower() ==
            significance.lower()]
    if entry_type:
        filtered = filtered[
            filtered["Entry_Type"].str.lower() ==
            entry_type.lower()]
    if trip_type:
        filtered = filtered[
            filtered["Trip_Type"] == trip_type]
    filtered = filtered.sort_values(
        ["Google review rating",
         "Number of google review in lakhs"],
        ascending=[False, False])
    return filtered.head(top_n)

def find_hotels_nearby(place_lat, place_lon,
                        place_state,
                        max_distance_km=50,
                        star_preference=None,
                        accommodation=None,
                        must_have_amenities=None,
                        top_n=3):
    if place_lat is None or place_lon is None:
        state_hotels = hotels[
            hotels["state"].str.lower() ==
            place_state.lower()]
        if len(state_hotels) > 0:
            best_city = state_hotels[
                "city"].value_counts().index[0]
            city_data = city_coords[
                city_coords["city"] == best_city]
            if len(city_data) > 0:
                place_lat = city_data.iloc[0]["lat"]
                place_lon = city_data.iloc[0]["lon"]
    if place_lat is None:
        return pd.DataFrame()
    hotels_copy = hotels.copy()
    hotels_copy["distance_km"] = hotels_copy.apply(
        lambda row: haversine(
            place_lat, place_lon,
            row["latitude"], row["longitude"])
        if pd.notna(row["latitude"]) else 999, axis=1)
    nearby = hotels_copy[
        hotels_copy["distance_km"] <=
        max_distance_km].copy()
    if star_preference:
        nearby = nearby[
            nearby["star_category"] == star_preference]
    if accommodation:
        nearby = nearby[
            nearby["accommodation_type"] == accommodation]
    if must_have_amenities:
        for amenity in must_have_amenities:
            if amenity in nearby.columns:
                nearby = nearby[nearby[amenity] == 1]
    nearby = nearby[nearby["recommended"] == 1]
    nearby = nearby.sort_values(
        "quality_score_final",
        ascending=False, na_position="last")
    return nearby.head(top_n)

def find_nearest_city_with_hotels(
    place_lat, place_lon, place_state,
    min_hotels=5, max_city_distance=200):
    state_cities = hotels[
        hotels["state"].str.lower() ==
        place_state.lower()
    ].groupby("city").size().reset_index(
        name="hotel_count")
    state_cities = state_cities[
        state_cities["hotel_count"] >= min_hotels]
    if len(state_cities) == 0:
        return None, None, None
    best_city = None
    best_dist = 999
    best_lat = None
    best_lon = None
    for _, city_row in state_cities.iterrows():
        city = city_row["city"]
        city_data = city_coords[
            city_coords["city"] == city]
        if len(city_data) == 0:
            continue
        clat = city_data.iloc[0]["lat"]
        clon = city_data.iloc[0]["lon"]
        if place_lat and place_lon:
            dist = haversine(
                place_lat, place_lon, clat, clon)
            if dist < best_dist and dist > 1 and                dist <= max_city_distance:
                best_dist = dist
                best_city = city
                best_lat = clat
                best_lon = clon
    return best_city, best_lat, best_lon

def find_hotels_nearby_dynamic(
    place_lat, place_lon, place_state,
    star_preference=None, accommodation=None,
    must_have_amenities=None, top_n=3,
    min_hotels=2):
    for radius in [30, 50]:
        result = find_hotels_nearby(
            place_lat, place_lon, place_state,
            max_distance_km=radius,
            star_preference=star_preference,
            accommodation=accommodation,
            must_have_amenities=must_have_amenities,
            top_n=top_n)
        if len(result) >= min_hotels:
            return result, radius, False
    result = find_hotels_nearby(
        place_lat, place_lon, place_state,
        max_distance_km=50,
        star_preference=star_preference,
        accommodation=accommodation,
        must_have_amenities=must_have_amenities,
        top_n=top_n)
    return result, 50, len(result) < min_hotels
