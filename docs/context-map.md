# Context Map — Data Ownership & Replication

| Entity / Field | Owner (System of Record) | Consumers | Mechanism |
|----------------|--------------------------|-----------|-----------|
| customers, addresses | Customer Service | Order (for delivery snapshot) | API call at order time → snapshot |
| restaurants, menu_items | Restaurant Service | Order (price/availability validation) | API call at order time → snapshot of `restaurant_name`, `item_name`, `unit_price` |
| orders, order_items | Order Service | Payment, Delivery | order_id passed by reference |
| payments | Payment Service | Order (updates payment_status) | Synchronous return value of `POST /charge` |
| drivers, deliveries | Delivery Service | Order (status lookup) | API call by order_id |

## No shared tables / cross-DB joins

- Order Service stores **denormalized snapshots** taken at the moment the order is placed; it never joins to Customer or Restaurant DBs.
- Payment Service references `order_id` as an opaque identifier — no FK across DBs.
- Delivery Service references `order_id` similarly.

## Replicated read-models (future scope)

If event-driven replication is added, candidates are:
- `restaurant_open_status` cache in Order Service (TTL 30 s) to avoid hot-path call.
- `customer_address_book` cached in Order Service after first lookup per order.
