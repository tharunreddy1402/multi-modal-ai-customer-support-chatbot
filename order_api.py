
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Customer Order API")

orders = {
    "ORD1001": {
        "order_id": "ORD1001",
        "product": "Laptop Pro 15",
        "status": "Shipped",
        "delivery": "Expected within 2 days"
    },
    "ORD1002": {
        "order_id": "ORD1002",
        "product": "Wireless Mouse X1",
        "status": "Processing",
        "delivery": "Expected within 5 days"
    },
    "ORD1003": {
        "order_id": "ORD1003",
        "product": "Laptop Pro 15",
        "status": "Delivered",
        "delivery": "Delivered successfully"
    }
}


@app.get("/")
def home():
    return {"message": "Customer Order API is running"}


@app.get("/orders/{order_id}")
def get_order(order_id: str):

    order = orders.get(order_id.upper())

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order
