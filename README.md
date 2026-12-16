
# Order Routing API

## 1. Project Overview

The Order Routing API is a Python-based REST API that automatically assigns suitable drivers and trucks to delivery orders.

The system evaluates order requirements, driver availability, truck capacity, vehicle features, depot locations, and driving-hour restrictions before making an assignment.

If no suitable driver and truck combination is available, the API returns the reasons why the order cannot be assigned.

## 2. Technologies Used

- Python 3.13
- FastAPI
- Pandas
- Pydantic
- Uvicorn
- Pytest
- Git and GitHub

## 3. Project Structure

```text
order-routing-api-python/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── routing.py
│
├── data/
│   ├── drivers.csv
│   ├── trucks.csv
│   └── orders.csv
│
├── tests/
│   ├── test_api.py
│   └── test_routing.py
│
├── requirements.txt
├── README.md
└── .gitignore
```

## 4. Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd order-routing-api-python
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 5. Run the Application

```bash
python -m uvicorn app.main:app --reload
```

API base URL:

http://127.0.0.1:8000

Swagger documentation:

http://127.0.0.1:8000/docs

## 6. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Check API status |
| GET | /drivers | Retrieve drivers |
| GET | /trucks | Retrieve trucks |
| POST | /orders/route | Assign a single order |
| POST | /orders/route-batch | Assign multiple orders |
| GET | /assignments | Retrieve all assignments |
| GET | /assignments/{order_id} | Retrieve one assignment |
| DELETE | /assignments/{order_id} | Cancel an assignment |
| POST | /assignments/{order_id}/complete | Complete an assignment |

Drivers and trucks endpoints support the optional `available_only` query parameter.

## 7. Routing Business Rules

The system validates the following conditions:

1. Driver must be on duty.
2. Truck must be available.
3. Driver and truck must not already be assigned.
4. Truck must support the order's weight and volume.
5. Temperature-controlled orders require refrigerated trucks.
6. Hazmat orders require hazmat-approved trucks and certified drivers.
7. Trucks with GVW above 7500 kg require HMV-licensed drivers.
8. Driver and truck must belong to the same depot.
9. Estimated driving hours must not exceed 9 hours per day.
10. Pickup location must be within 100 km of the depot.

## 8. Distance and Trip Estimation

The system uses the Haversine formula to calculate straight-line geographical distance.

Estimated trip distance:

Depot-to-pickup distance + pickup-to-drop distance.

Estimated trip duration:

Total distance / 40 km/h + 0.5 hours handling time.

Depot coordinates are approximate city-level coordinates.

## 9. Driver and Truck Selection

When multiple valid combinations are available, the system calculates a score.

Scoring factors:

- Driver rating: rating multiplied by 10.
- Truck weight utilization: utilization multiplied by 20.
- A penalty of 5 points is applied when a hazmat-certified driver is assigned to a non-hazmat order.

The valid combination with the highest score is selected.

## 10. Additional Features

- Idempotent order routing prevents duplicate assignments.
- Thread locking protects assignment operations within a single application process.
- Batch routing processes express orders before standard orders.
- Cancellation releases the assigned driver and truck.
- Completion updates the driver's daily driving hours and releases resources.
- Pydantic validates incoming API requests.

## 11. Data Quality

The supplied CSV datasets were inspected.

| Dataset | Records | Missing Values | Duplicate Rows |
|---|---:|---:|---:|
| Drivers | 30 | 0 | 0 |
| Trucks | 32 | 0 | 0 |
| Orders | 30 | 0 | 0 |

No missing values or duplicate rows were found.

## 12. Testing

Run automated tests:

```bash
python -m pytest -v
```

Current test result: 17 tests passed.

Tests cover API endpoints, input validation, capacity restrictions, driving-hour restrictions, duplicate assignment prevention, cancellation, and order completion.

## 13. Assumptions and Limitations

- Assignment state is maintained in memory.
- Assignments and updated driving hours are not persisted after application restart.
- Thread locking protects operations within one application process, not multiple application workers or distributed instances.
- Depot coordinates are approximate.
- Distance is estimated using straight-line geographical distance rather than actual road routes.
- Trip speed is assumed to be 40 km/h.
- The current scoring model prioritizes driver rating and weight utilization.

## 14. Future Improvements

- Use a database such as PostgreSQL for persistent assignments.
- Implement distributed locking for multiple application instances.
- Integrate real road-distance and traffic APIs.
- Improve the scoring model using delivery time, volume utilization, and operational costs.
- Add authentication and role-based authorization.

