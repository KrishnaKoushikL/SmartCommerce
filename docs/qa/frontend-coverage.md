# Frontend coverage | 12 December 2026

Vitest and React Testing Library passed 14 of 14 cases in 3.49 seconds, with no failures or skips. V8 included all source JS and JSX, including the browser entry point.

| Measure | Covered | Total | Percentage |
|---|---:|---:|---:|
| Statements | 269 | 353 | 76.20% |
| Branches | 234 | 302 | 77.48% |
| Functions | 99 | 141 | 70.21% |
| Lines | 252 | 325 | 77.53% |

Cases exercise customer registration, role guards, sign-in, expiration, filter submission, text rendering, sold-out products, loading and retry states, cart persistence, stock conflicts, lost-response retries, cancellation, admin KPIs, pricing and restock. The Axios adapter is replaced. The chart renderer is stubbed in jsdom. Playwright separately exercises the real application. Browser coverage is not added to V8 totals.

Administrator modules were the least covered component group (57.74% statements). The browser bootstrap is exercised through Playwright only. Local artifacts are frontend/coverage/index.html and frontend/coverage/coverage-summary.json.
