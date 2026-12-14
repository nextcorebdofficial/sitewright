# Optimization: visitors, sales and speed

Measure, change one thing you can name, measure again. Report both numbers and how they were taken.

## 11. UX optimization
- Do: walk the primary tasks as a new visitor; cut steps and fields; clear navigation and labels; helpful errors; visible feedback after every action.
- Verify: task step counts before and after; where possible watch 3-5 real users, or review drop-off data.

## 12. CRO (conversion rate optimization)
- Do: define the funnel and track each step; find the largest drop; above the fold say what, for whom and why, with one clear action; answer objections near the button (price, delivery, returns, trust); shorten checkout; allow guest checkout.
- Verify: conversion rate per step over a comparable period. No fake urgency, fake scarcity or hidden fees.

## 13. Landing page optimization
- Do: match the ad's promise in the headline; one goal; little navigation; proof that is real; fast on mobile data; pass campaign parameters into the recorded lead or order.
- Verify: test each ad's link on a phone; conversion event fires once.

## 14. A/B testing
- Do: write the hypothesis and success metric first; estimate the sample size from current conversion and the smallest change worth having; split consistently per visitor; do not let test variants get indexed separately.
- Verify: run whole weeks until the planned sample; do not stop at the first good day. With little traffic, say a test cannot decide it and use user testing instead.

## 15. Mobile optimization
- Do: design from 360px; 44px touch targets; correct input types and autofill; no hover-only actions; sticky primary action where it helps; small payloads.
- Verify: a real phone if available, otherwise device emulation; throttled network.

## 16. Accessibility
- Do: target WCAG 2.2 AA; semantic HTML, keyboard, focus, contrast, labels, alt text, captions, zoom 200%, reduced motion.
- Verify: automated scan (axe or Lighthouse) and a manual keyboard and screen reader pass. A clean scan alone is not conformance.

## 17. Page speed and Core Web Vitals
- Targets at the 75th percentile: LCP 2.5s or less, INP 200ms or less, CLS 0.1 or less.
- LCP: fast server response, preload the hero image or font, no render-blocking extras.
- INP: less JavaScript, split long tasks, defer third-party scripts.
- CLS: reserve space for images, ads, fonts and banners.
- Verify: Lighthouse on the production build for lab numbers; field data (PageSpeed Insights, Search Console) once there is traffic. Say which kind each number is.

## 18. Code and database optimization
- Code: remove unused code and dependencies, split bundles by route, cache what rarely changes, move slow work to background jobs, stream or paginate large results.
- Database: find slow queries from logs, check them with `EXPLAIN`, add indexes that match filters and sorting, remove N+1 queries, pool connections, archive old rows.
- Verify: timings before and after on realistic data volume; tests still pass. Do not rewrite working code for speed without a measurement showing it matters.
