
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app import routing


# --------------------------------------------------
# 1. CREATE FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="Order Routing API",
    description="API for assigning delivery orders to drivers and trucks",
    version="1.0.0"
)


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

drivers_df, trucks_df, orders_df = routing.load_data()


# --------------------------------------------------
# 3. ORDER REQUEST MODEL
# --------------------------------------------------

class OrderRequest(BaseModel):

    order_id: str = Field(min_length=1)
    customer: str = Field(min_length=1)

    pickup_lat: float = Field(ge=-90, le=90)
    pickup_lon: float = Field(ge=-180, le=180)

    drop_lat: float = Field(ge=-90, le=90)
    drop_lon: float = Field(ge=-180, le=180)

    weight_kg: float = Field(gt=0)
    volume_m3: float = Field(gt=0)

    temp_controlled: bool
    hazmat: bool

    priority: Literal["standard", "express"]


# --------------------------------------------------
# 4. HOME ENDPOINT
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "Welcome to Order Routing API"
    }


# --------------------------------------------------
# 5. HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "UP",
        "message": "Order Routing API is running"
    }


# --------------------------------------------------
# 6. GET ALL DRIVERS
# --------------------------------------------------

@app.get("/drivers")
def get_drivers(available_only: bool = False):

    data = drivers_df.copy()

    if available_only:

        data = data[
            data["on_duty"].apply(routing.to_bool)
            & ~data["driver_id"].astype(str).isin(
                routing.assigned_drivers
            )
        ]

    records = (
        data.astype(object)
        .where(data.notna(), None)
        .to_dict(orient="records")
    )

    return {
        "total": len(records),
        "drivers": records
    }


# --------------------------------------------------
# 7. GET ALL TRUCKS
# --------------------------------------------------

@app.get("/trucks")
def get_trucks(available_only: bool = False):

    data = trucks_df.copy()

    if available_only:

        data = data[
            (data["status"].astype(str).str.lower() == "available")
            & ~data["truck_id"].astype(str).isin(
                routing.assigned_trucks
            )
        ]

    records = (
        data.astype(object)
        .where(data.notna(), None)
        .to_dict(orient="records")
    )

    return {
        "total": len(records),
        "trucks": records
    }


# --------------------------------------------------
# 8. ROUTE ONE ORDER
# --------------------------------------------------

@app.post("/orders/route")
def route_one_order(order: OrderRequest):

    order_data = order.model_dump()

    result = routing.route_order(
        order_data,
        drivers_df,
        trucks_df
    )

    return result


# --------------------------------------------------
# 9. ROUTE MULTIPLE ORDERS
# --------------------------------------------------

@app.post("/orders/route-batch")
def route_batch(orders: list[OrderRequest]):

    if not orders:
        raise HTTPException(
            status_code=400,
            detail="At least one order is required"
        )

    # Process express orders before standard orders.
    indexed_orders = list(enumerate(orders))

    sorted_orders = sorted(
        indexed_orders,
        key=lambda item: (
            0 if item[1].priority == "express" else 1,
            item[0]
        )
    )

    results = [None] * len(orders)

    for original_index, order in sorted_orders:

        result = routing.route_order(
            order.model_dump(),
            drivers_df,
            trucks_df
        )

        results[original_index] = result

    return {
        "total_orders": len(orders),
        "results": results
    }


# --------------------------------------------------
# 10. GET ALL ASSIGNMENTS
# --------------------------------------------------

@app.get("/assignments")
def get_assignments():

    data = routing.get_all_assignments()

    return {
        "total": len(data),
        "assignments": data
    }


# --------------------------------------------------
# 11. GET ONE ASSIGNMENT
# --------------------------------------------------

@app.get("/assignments/{order_id}")
def get_one_assignment(order_id: str):

    result = routing.get_assignment(order_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Assignment not found"
        )

    return result


# --------------------------------------------------
# 12. CANCEL ASSIGNMENT
# --------------------------------------------------

@app.delete("/assignments/{order_id}")
def cancel_order(order_id: str):

    result = routing.cancel_assignment(order_id)

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return result


# --------------------------------------------------
# 13. COMPLETE ASSIGNMENT
# --------------------------------------------------

@app.post("/assignments/{order_id}/complete")
def complete_order(order_id: str):

    result = routing.complete_assignment(
        order_id,
        drivers_df
    )

    if not result["success"]:
        raise HTTPException(
            status_code=404,
            detail=result["message"]
        )

    return result
