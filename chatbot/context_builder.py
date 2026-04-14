def build_plant_context(
    site_name,
    solar_health_score,
    health_status,
    risk_prediction,
    maintenance_prediction,
    generation_df,
    inverter_df
):
    context = {
        "site": site_name,
        "health_score": solar_health_score,
        "health_status": health_status,
        "risk": risk_prediction,
        "maintenance": maintenance_prediction,
        "latest_generation": generation_df.tail(1).to_dict(),
        "avg_pr": round(generation_df["performance_ratio"].mean(), 2),
        "voltage_avg": round(inverter_df["voltage"].mean(), 2)
    }

    return context