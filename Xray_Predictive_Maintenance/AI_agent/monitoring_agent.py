def build_machine_state(measurements):
    temps = [m["value"] for m in measurements]

    avg_temp = sum(temps) / len(temps)
    max_temp = max(temps)
    trend = (temps[-1] - temps[0]) / len(temps)

    state = {
        "avg_temp": round(avg_temp, 2),
        "max_temp": round(max_temp, 2),
        "trend": round(trend, 4),
        "data_points": len(temps)
    }

    return state
