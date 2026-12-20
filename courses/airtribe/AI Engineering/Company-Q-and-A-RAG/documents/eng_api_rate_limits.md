# Public API Rate Limits

## Limits per plan

| Plan | Requests per minute |
|---|---|
| Free | 60 |
| Pro | 600 |
| Enterprise | 6,000 |

## Exceeding the limit

When a client exceeds its limit the API returns HTTP status 429 and a Retry-After header with the number of seconds to wait.

