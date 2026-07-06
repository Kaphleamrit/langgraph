# Database Connection Exhaustion

Symptoms include high connection-pool utilization, database connection timeout errors, HTTP 500 responses, and high latency while database CPU remains normal.

Recommended response:

1. Confirm recent configuration or deployment changes.
2. Restore the previous known safe connection-pool size.
3. Restart affected application instances only after human approval.
4. Monitor HTTP 500 rate, p95 latency, and pool utilization.

