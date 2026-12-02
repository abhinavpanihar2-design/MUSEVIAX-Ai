# Museviax API

Base URL `http://localhost:8000`. Interactive docs: `/docs`. All errors share one shape:

```json
{ "error": { "code": "not_an_image", "message": "This file is not a readable image..." } }
```

Owner endpoints need `Authorization: Bearer <access_token>`.

## System
| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | `{status, database, ai}`. `database` is `connected` or `unreachable` |
| GET | `/api/ai/status` | Which clothing detector is active and why, if unavailable |

## Auth (store owners)
| Method | Path | Body | Result |
|---|---|---|---|
| POST | `/api/auth/register` | `{email, password (8-64, letter+number), full_name, store_name}` | 201 `{access_token, user, store}`; 409 `email_taken` |
| POST | `/api/auth/login` | `{email, password}` | `{access_token, user, store}`; 401 `invalid_credentials` |
| GET | `/api/auth/me` | | `{user, store}` |

## Customer (no account)
| Method | Path | Notes |
|---|---|---|
| GET | `/api/public/stores` | `[{name, slug, is_sample, available_products}]` |
| POST | `/api/stylist/analyze` | multipart: `image` (file), `store_slug`, `consent_store_image` (bool, default false). Returns the full analysis + `recommendations` |
| GET | `/api/stylist/sessions/{id}` | Re-fetch a result (unguessable UUID) |
| POST | `/api/stylist/interactions` | `{session_id, recommendation_id, interaction_type:"click"}`; one tap counted per recommendation |

Analyse errors: `400` `not_an_image` / `unsupported_format` / `image_too_small` / `image_blank` / `corrupt_image`; `413` `file_too_large`; `422` `no_clothing_detected` / `no_outfit_region` / `detector_failed`; `404` `store_not_found`; `429` `rate_limited`.

### Analysis response (abridged)
```json
{
  "session_id": "uuid", "score": 86, "score_label": "Excellent",
  "score_breakdown": [{"key":"harmony","label":"Colour harmony","points":31.5,"max_points":43.8,"explanation":"..."}],
  "style": {"label":"Classic Neutral","description":"...","basis":"Estimated from colour only..."},
  "colors": [{"hex":"#14274f","name":"Navy","percentage":52.0,"is_neutral":true}],
  "categories_supported": false, "categories": [],
  "coordination": {"type":"neutral","label":"Neutral palette","explanation":"...","neutral_percentage":100,"main_colour_count":2},
  "strengths": ["..."], "suggestions": ["..."], "warnings": ["..."],
  "detector": {"name":"colour-only (no clothing model)","supports_categories":false,"status":"unavailable","reason":"..."},
  "store": {"name":"...","slug":"...","is_sample":false},
  "recommendations": [{"recommendation_id":1,"match_score":78,"reason":"...","product":{"id":1,"name":"...","price_inr":1499,"category":"Tops","sizes_available":["S","M"],"stock_status":"in_stock","images":["/uploads/products/x.jpg"],"is_sample":false}}],
  "image_saved": false
}
```

## Store owner (auth required; always scoped to your store)
| Method | Path | Notes |
|---|---|---|
| GET | `/api/owner/products?q=&category=&status=` | `status`: `in_stock`, `out_of_stock`, `hidden` |
| POST | `/api/owner/products` | `{name, description, price_inr, category, color_hex?, is_available, sizes:[{label, quantity}]}` |
| GET / PUT / DELETE | `/api/owner/products/{id}` | PUT replaces sizes/stock; another store's id returns 404 |
| POST | `/api/owner/products/{id}/images` | multipart `image`; max 6 per product; sets colour from the photo if none set |
| DELETE | `/api/owner/products/{id}/images/{image_id}` | |
| GET | `/api/owner/stats` | products, sessions, average score, recommendation taps, top products, 7-day series |
| GET | `/api/owner/activity` | recent sessions with taps |
| GET | `/api/owner/sessions/{id}/image` | Photo, only if the customer consented |

Categories: `Tops, Bottoms, Dresses, Outerwear, Footwear, Accessories`.
