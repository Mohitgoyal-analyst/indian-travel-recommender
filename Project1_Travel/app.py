
from flask import Flask, render_template, request
from recommendation_engine import (
    recommend_places,
    find_hotels_nearby_dynamic,
    find_nearest_city_with_hotels
)
import pandas as pd

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():
    results = None

    if request.method == "POST":
        # Get user inputs
        zone = request.form.get("zone") or None
        significance = request.form.get(
            "significance") or None
        entry_type = request.form.get(
            "entry_type") or None
        trip_type = request.form.get(
            "trip_type") or None
        star_preference = request.form.get(
            "star_preference") or None

        # Get place recommendations
        places_result = recommend_places(
            zone=zone,
            significance=significance,
            entry_type=entry_type,
            trip_type=trip_type,
            top_n=3)

        results = []

        for _, place in places_result.iterrows():
            place_lat = place.get("latitude")
            place_lon = place.get("longitude")

            # Find nearby hotels
            hotels_result, radius, use_nearest = \
                find_hotels_nearby_dynamic(
                    place_lat, place_lon,
                    place["State"],
                    star_preference=star_preference,
                    top_n=3)

            nearest_city = None
            if use_nearest or radius > 50:
                nearest_city, city_lat, city_lon = \
                    find_nearest_city_with_hotels(
                        place_lat, place_lon,
                        place["State"])
                if nearest_city:
                    hotels_result, radius, _ = \
                        find_hotels_nearby_dynamic(
                            city_lat, city_lon,
                            place["State"],
                            star_preference=None,
                            top_n=3)

            # Format hotels
            hotels_list = []
            for _, hotel in hotels_result.iterrows():
                amenities = []
                if hotel["Has_Internet"]:
                    amenities.append("WiFi")
                if hotel["AC"]:
                    amenities.append("AC")
                if hotel["Breakfast"]:
                    amenities.append("Breakfast")
                if hotel["Pool"]:
                    amenities.append("Pool")

                review_count = hotel["site_review_count"]
                if pd.isna(review_count) or \
                   review_count == 0:
                    verified = "Unverified"
                elif review_count < 5:
                    verified = "Few reviews"
                else:
                    verified = "Verified"

                hotels_list.append({
                    "name": hotel["property_name"],
                    "star_category": hotel["star_category"],
                    "rating": hotel["site_review_rating"],
                    "distance": round(
                        hotel["distance_km"], 1),
                    "reviews": int(review_count)
                    if pd.notna(review_count) else 0,
                    "amenities": ", ".join(amenities)
                    if amenities else "Basic",
                    "quality": round(
                        hotel["quality_score_final"], 2)
                    if pd.notna(
                        hotel["quality_score_final"])
                    else "N/A",
                    "verified": verified
                })

            results.append({
                "name": place["Name"],
                "city": place["City"],
                "state": place["State"],
                "type": place["Significance_Group"],
                "rating": place["Google review rating"],
                "entry_type": place["Entry_Type"],
                "fee": place["Entrance Fee in INR"],
                "time": place[
                    "time needed to visit in hrs"],
                "best_time": place["Best Time to visit"],
                "dslr": place["DSLR Allowed"],
                "hotels": hotels_list,
                "nearest_city": nearest_city,
                "radius": radius
            })

    return render_template("index.html",
                           results=results)

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
