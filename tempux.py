#!/usr/bin/env python3
"""
Aplicação de Previsão do Tempo para Ubuntu usando a API do IPMA (Instituto Português do Mar e da Atmosfera).
API de dados abertos: https://api.ipma.pt/
"""

import json
import os
import sys
import urllib.request
from datetime import datetime

API_BASE = "https://api.ipma.pt/open-data"

CITIES_URL = f"{API_BASE}/distrits-islands.json"
WEATHER_TYPES_URL = f"{API_BASE}/weather-type-classe.json"
WIND_CLASSES_URL = f"{API_BASE}/wind-speed-daily-classe.json"
PRECIP_CLASSES_URL = f"{API_BASE}/precipitation-classe.json"


WEEKDAYS_PT = {
    0: "Segunda", 1: "Terça", 2: "Quarta", 3: "Quinta",
    4: "Sexta", 5: "Sábado", 6: "Domingo",
}


def fetch_json(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        print(f"Erro ao obter {url}: {e}")
        sys.exit(1)


def load_cities():
    data = fetch_json(CITIES_URL)
    return sorted(data["data"], key=lambda c: c["local"])


def load_weather_types():
    data = fetch_json(WEATHER_TYPES_URL)
    return {wt["idWeatherType"]: wt for wt in data["data"]}


def load_wind_classes():
    data = fetch_json(WIND_CLASSES_URL)
    return {int(wc["classWindSpeed"]): wc for wc in data["data"]}


def load_precip_classes():
    data = fetch_json(PRECIP_CLASSES_URL)
    return {int(pc["classPrecInt"]): pc for pc in data["data"]}


def get_forecast(global_id):
    url = f"{API_BASE}/forecast/meteorology/cities/daily/{global_id}.json"
    return fetch_json(url)


def pick_city(cities):
    districts = {}
    for c in cities:
        d = c.get("idDistrito", 0)
        if d not in districts:
            districts[d] = []
        districts[d].append(c)

    print("\nDistritos disponíveis:")
    dist_list = sorted(districts.keys())
    for i, d in enumerate(dist_list, 1):
        name = get_district_name(d)
        print(f"  {i:>2}. {name}")

    while True:
        try:
            choice = input("\nSelecione um distrito pelo número: ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(dist_list):
                break
        except ValueError:
            pass
        print("Seleção inválida.")

    selected_dist = dist_list[idx]
    city_list = districts[selected_dist]

    if len(city_list) == 1:
        return city_list[0]

    print(f"\nCidades em {get_district_name(selected_dist)}:")
    for i, c in enumerate(city_list, 1):
        print(f"  {i:>2}. {c['local']}")

    while True:
        try:
            choice = input("\nSelecione uma cidade pelo número: ").strip()
            idx = int(choice) - 1
            if 0 <= idx < len(city_list):
                return city_list[idx]
        except ValueError:
            pass
        print("Seleção inválida.")


def get_district_name(dist_id):
    names = {
        1: "Aveiro", 2: "Beja", 3: "Braga", 4: "Bragança",
        5: "Castelo Branco", 6: "Coimbra", 7: "Évora", 8: "Faro",
        9: "Guarda", 10: "Leiria", 11: "Lisboa", 12: "Portalegre",
        13: "Porto", 14: "Santarém", 15: "Setúbal", 16: "Viana do Castelo",
        17: "Vila Real", 18: "Viseu",
        31: "Funchal (Madeira)", 32: "Porto Santo (Madeira)",
        41: "Vila do Porto (Açores)", 42: "Ponta Delgada (Açores)",
        43: "Angra do Heroísmo (Açores)", 44: "Santa Cruz da Graciosa (Açores)",
        45: "Velas (Açores)", 46: "Madalena (Açores)",
        47: "Horta (Açores)", 48: "Santa Cruz das Flores (Açores)",
        49: "Vila do Corvo (Açores)",
    }
    return names.get(dist_id, f"Distrito {dist_id}")


def display_forecast(city, forecast, wt_map, wind_map, precip_map):
    name = city["local"]
    lat = city["latitude"]
    lon = city["longitude"]

    print(f"\n{'='*60}")
    print(f"  Previsão do Tempo para {name}")
    print(f"  Localização: {lat}, {lon}")
    print(f"{'='*60}")

    data_update = forecast.get("dataUpdate", "")
    if data_update:
        try:
            dt = datetime.fromisoformat(data_update.replace("Z", "+00:00"))
            print(f"  Última atualização: {dt.strftime('%Y-%m-%d %H:%M UTC')}")
        except ValueError:
            print(f"  Última atualização: {data_update}")
    print()

    for day in forecast["data"]:
        date_str = day["forecastDate"]
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            weekday = WEEKDAYS_PT.get(dt.weekday(), "")
        except ValueError:
            weekday = ""

        t_min = day.get("tMin", "N/A")
        t_max = day.get("tMax", "N/A")
        precip_prob = day.get("precipitaProb", "N/A")
        wind_dir = day.get("predWindDir", "N/A")
        wind_class_id = day.get("classWindSpeed")
        weather_type_id = day.get("idWeatherType")
        precip_class_id = day.get("classPrecInt")

        wt = wt_map.get(weather_type_id, {}).get("descWeatherTypePT", "N/D")
        wc = wind_map.get(int(wind_class_id), {}).get("descClassWindSpeedDailyPT", "N/D") if wind_class_id else "N/D"
        pc = precip_map.get(int(precip_class_id), {}).get("descClassPrecIntPT", "N/D") if precip_class_id else "N/D"

        print(f"  {weekday:<10} {date_str}")
        print(f"  {'─'*50}")
        print(f"    Tempo:         {wt}")
        print(f"    Temp Mín:      {t_min}°C")
        print(f"    Temp Máx:      {t_max}°C")
        print(f"    Precipitação:  {precip_prob}%  ({pc})")
        print(f"    Vento:         {wind_dir} ({wc})")
        print()


def main():
    os.system("")  # enable ANSI on Windows, harmless on Linux
    print("""                                                         
   d8P                                                   
d888888P                                                 
  ?88'   d8888b  88bd8b,d88b ?88,.d88b,?88   d8P?88,  88P
  88P   d8b_,dP  88P'`?8P'?8b`?88'  ?88d88   88  `?8bd8P'
  88b   88b     d88  d88  88P  88b  d8P?8(  d88  d8P?8b, 
  `?8b  `?888P'd88' d88'  88b  888888P'`?88P'?8bd8P' `?8b
                               88P'                      
                              d88                        
                              ?8P                        """)
    print("  Previsão do Tempo para Portugal")
    print(f"  Fonte: IPMA (https://www.ipma.pt)")
    print()

    print("A carregar dados...")
    cities = load_cities()
    weather_types = load_weather_types()
    wind_classes = load_wind_classes()
    precip_classes = load_precip_classes()

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:]).lower()
        matches = [c for c in cities if query in c["local"].lower()]
        if not matches:
            print(f"Nenhuma cidade encontrada para '{query}'.")
            print("Cidades disponíveis:")
            for c in cities:
                print(f"  {c['local']}")
            sys.exit(1)
        city = matches[0]
        if len(matches) > 1:
            print(f"Múltiplas correspondências para '{query}'. A usar a primeira: {city['local']}")
    else:
        city = pick_city(cities)

    print(f"\nA obter previsão para {city['local']}...")
    forecast = get_forecast(city["globalIdLocal"])

    display_forecast(city, forecast, weather_types, wind_classes, precip_classes)

    input("\nPrima ENTER para sair...")


if __name__ == "__main__":
    main()
