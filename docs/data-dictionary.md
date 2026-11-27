# Data Dictionary — Processed Restaurants

Source dataset: [ManikaSaini/zomato-restaurant-recommendation](https://huggingface.co/datasets/ManikaSaini/zomato-restaurant-recommendation) (Bangalore Zomato listings, ~51.7k raw rows).

Ingest command:

```bash
python -m src.ingestion.load_dataset
```

Output default: `data/processed/restaurants.parquet`

## Canonical fields

| Field | Type | Source / derivation | Notes |
|---|---|---|---|
| `id` | string | SHA1 of `name\|address\|location` | Stable key `r_<12 hex chars>` |
| `name` | string | `name` | Rows without a name are dropped |
| `location` | string \| null | `location` | Locality (e.g. Banashankari) |
| `city` | string | derived | Always `Bangalore` for this dataset |
| `cuisines` | string[] | `cuisines` | Split on `,` `/` `;` `\|`; trimmed; deduped |
| `cost_for_two` | number \| null | `approx_cost(for two people)` | Parses values like `1,200`; invalid/outlier → null |
| `budget_band` | `low` \| `medium` \| `high` \| null | derived from cost | See thresholds below |
| `rating` | number \| null | `rate` | Parses `4.1/5`; `NEW`/`-` → null; clamped to 0–5 |
| `votes` | number \| null | `votes` | Non-negative integer |
| `attributes` | string[] | `rest_type`, `listed_in(type)`, flags | Includes signals like `quick service`, `book table` |
| `raw` | object | selected raw fields | `url`, `address`, `rest_type`, listing metadata — **not** full reviews |

## Budget band thresholds (INR, cost for two)

| Band | Rule |
|---|---|
| `low` | `cost_for_two <= 500` |
| `medium` | `500 < cost_for_two <= 1000` |
| `high` | `cost_for_two > 1000` |
| `null` | cost missing / unparseable |

## Cleaning assumptions

- Duplicate `id`s keep the row with highest `votes`, then highest `rating`
- Cuisine / location strings are whitespace-normalized; matching is case-insensitive later
- Huge raw fields (`reviews_list`, `menu_item`) are **not** persisted in processed output
- Atomic write: temp file then replace, to avoid corrupt partial artifacts

## Offline reload

Once `data/processed/restaurants.parquet` exists, `RestaurantStore` loads it at app startup with **no network** access required.
