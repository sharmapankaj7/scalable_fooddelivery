# ER Diagrams (per service)

## Customer Service
```mermaid
erDiagram
    CUSTOMERS ||--o{ ADDRESSES : has
    CUSTOMERS {
        int customer_id PK
        string name
        string email
        string phone
        datetime created_at
    }
    ADDRESSES {
        int address_id PK
        int customer_id FK
        string line1
        string area
        string city
        string pincode
        datetime created_at
    }
```

## Restaurant Service
```mermaid
erDiagram
    RESTAURANTS ||--o{ MENU_ITEMS : offers
    RESTAURANTS {
        int restaurant_id PK
        string name
        string cuisine
        string city
        float rating
        bool is_open
        datetime created_at
    }
    MENU_ITEMS {
        int item_id PK
        int restaurant_id FK
        string name
        string category
        float price
        bool is_available
    }
```

## Order Service
> Snapshots `restaurant_name`, `address_city`, `item_name`, `unit_price` at order time → no cross-DB joins.
```mermaid
erDiagram
    ORDERS ||--o{ ORDER_ITEMS : contains
    ORDERS {
        int order_id PK
        int customer_id
        int restaurant_id
        int address_id
        string restaurant_name
        string address_city
        string order_status
        float order_total
        float tax
        float delivery_fee
        string payment_status
        string idempotency_key
        datetime created_at
    }
    ORDER_ITEMS {
        int order_item_id PK
        int order_id FK
        int item_id
        string item_name
        int quantity
        float price
    }
```

## Payment Service
```mermaid
erDiagram
    PAYMENTS {
        int payment_id PK
        int order_id
        float amount
        string method
        string status
        string reference
        datetime created_at
    }
    IDEMPOTENCY_KEYS {
        string key PK
        int payment_id
        string request_hash
        string response_json
        datetime created_at
    }
```

## Delivery Service
```mermaid
erDiagram
    DRIVERS ||--o{ DELIVERIES : performs
    DRIVERS {
        int driver_id PK
        string name
        string phone
        string vehicle_type
        bool is_active
    }
    DELIVERIES {
        int delivery_id PK
        int order_id
        int driver_id FK
        string status
        datetime assigned_at
        datetime picked_at
        datetime delivered_at
    }
```
