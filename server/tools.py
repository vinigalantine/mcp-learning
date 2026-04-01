import random
from schemas import WeatherResponse

WEATHER_DATA = {
    "são paulo": {"temperature": 20.0, "condition": "Cloudy"},
    "tokyo": {"temperature": 26.0, "condition": "Sunny"},
    "washington": {"temperature": 6.2, "condition": "Snowy"},
    "london": {"temperature": 12.1, "condition": "Foggy"},
    "dublin": {"temperature": 7.5, "condition": "Rainy"},
}


def get_weather(city: str) -> WeatherResponse:
    """Look up weather for a city

    Args:
        city (str): The target city

    Returns:
        WeatherResponse: An object containing current weather data for the specified city.
    """

    city_lower = city.lower().strip()

    if city_lower in WEATHER_DATA:
        data = WEATHER_DATA[city_lower]
        return WeatherResponse(
            city=city,
            temperature=data["temperature"],
            unit="celsius",
            condition=data["condition"],
        )

    return WeatherResponse(
        city=city,
        temperature=round(random.uniform(-5.0, 40.0), 1),
        unit="celsius",
        condition=random.choice(["Sunny", "Cloudy", "Rainy", "Windy", "Snowy"]),
    )
