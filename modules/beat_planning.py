def reorder_plan_items(conn, plan_id: int, outlet_codes: list[str], planned_date: str):
    for order, outlet_code in enumerate(outlet_codes, start=1):
        conn.execute(
            "UPDATE beat_plan_outlets SET visit_order=? WHERE plan_id=? AND outlet_code=? AND planned_date=?",
            (order, plan_id, outlet_code, planned_date),
        )
    conn.commit()
