# Browser verification | 12 December 2026

The final production-preview run passed 3/3 in 44.01 seconds. No browser cases failed or skipped. The application ran on loopback in Windows against a new local PostgreSQL database. The earlier run on smartcommerce_test also passed all three in 127.82 seconds.

| Playwright target | Final case duration | Result |
|---|---:|---|
| Chromium using installed Google Chrome | 12.835 s | Passed |
| Firefox | 15.871 s | Passed |
| WebKit | 15.117 s | Passed |

Each case registered a new customer, merged a guest cart after refresh, searched by name and category, forced a catalogue network failure and recovered, then double-clicked checkout. The first response was lost after server processing. The retry reused its key. Stock went from five to three, cancellation restored five and a later purchase used a new key. The admin workflow rejected shipping before confirmation, then confirmed, shipped and delivered. It checked the historical line, chart rendering, product creation, edit, restock, archive and audit log. Customer navigation was denied admin access and an invalid bearer produced a real 401 redirect.

The harness checked initial Tab focus, response headers, accessible order chart text and page overflow at 1440 by 960, 768 by 1024 and 390 by 844. It captured six screenshots per engine in frontend/dist/browser. These are viewport tests on Windows. Real touch devices, Safari and assistive technology sessions remain unverified. JUnit output is backend/htmlcov/e2e.xml.
