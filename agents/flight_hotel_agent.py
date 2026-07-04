# agents/flight_hotel_agent.py
from utils.api_clients import AmadeusClient, AIRLINE_CODES

def _resolve_city_code(destination_dict: dict) -> str:
    """
    Extract or resolve IATA city code from destination dict.
    Tries: 1) LLM-provided city_code, 2) Amadeus lookup using city name.
    """
    city_code = destination_dict.get("city_code")
    if city_code:
        return city_code.upper().strip()
    
    # Fallback: extract city name and look up via Amadeus
    destination_str = destination_dict["destination"]
    city_name = destination_str.split(",")[0].strip()  # e.g., "Athens, Greece" → "Athens"
    
    amadeus = AmadeusClient()
    resolved = amadeus.get_iata_code(city_name)
    return resolved


def find_flight_offers(origin: str, destination_dict: dict, departure_date: str, adults: int = 1) -> list:
    """
    Find flight offers using destination dict (with city_code).
    """
    city_code = _resolve_city_code(destination_dict)
    if not city_code:
        return [{"error": f"Could not resolve IATA code for {destination_dict['destination']}"}]

    amadeus = AmadeusClient()
    flights = amadeus.get_flight_offers(origin, city_code, departure_date, adults)
    if not flights:
        return [{"error": "No flight offers found."}]

    flight_offers = []
    for flight in flights[:3]:
        try:
            itin = flight["itineraries"][0]
            seg = itin["segments"][0]
            carrier_code = seg["carrierCode"]
            carrier_name = AIRLINE_CODES.get(carrier_code, carrier_code)  # fallback to code
            flight_offers.append({
                "price": flight["price"]["total"],
                "carrier_code": carrier_code,
                "carrier_name": carrier_name,
                "flight_number": seg["number"],
            })
        except (KeyError, IndexError):
            continue
    return flight_offers or [{"error": "No valid flight data."}]

