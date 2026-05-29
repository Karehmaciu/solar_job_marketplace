import math


def calculate_system(load_items):
    connected_watts = sum(item.connected_watts for item in load_items)
    daily_wh = sum(item.daily_wh for item in load_items)
    largest_surge = max([item.starting_surge_watts or 0 for item in load_items] or [0])
    inverter_size = max(connected_watts * 1.25, largest_surge)
    battery_wh = daily_wh * 1.5
    panel_watts = daily_wh / 4.5 * 1.25 if daily_wh else 0
    warnings = []
    if not load_items:
        warnings.append("Add at least one appliance to improve the estimate.")
    if any(not item.starting_surge_watts for item in load_items if item.load_type == "AC"):
        warnings.append("Some AC loads are missing starting surge values.")
    return {
        "connected_watts": round(connected_watts, 1),
        "daily_wh": round(daily_wh, 1),
        "daily_kwh": round(daily_wh / 1000, 2),
        "inverter_watts": int(math.ceil(inverter_size / 100) * 100) if inverter_size else 0,
        "battery_wh": int(math.ceil(battery_wh / 100) * 100) if battery_wh else 0,
        "panel_watts": int(math.ceil(panel_watts / 50) * 50) if panel_watts else 0,
        "warnings": warnings,
    }
