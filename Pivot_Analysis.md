# SCOPE DELTA ANALYSIS - Northstar Retail Co.
APHANE GINAH (Group 92 ) Sprint: Meridian Pivot

---

## 1. EXECUTIVE SUMMARY

This document captures all changes made during the Day 4 non-negotiable pivot from a polling-based inventory system to a webhook push model. The pivot was executed without deadline extension, maintaining compatibility for frontend clients.

- Original Deadline: Day 5 5:00 PM
- Pivot Announced: Day 4 9:00 AM
- Sprint Completed: On time
- Obsolete Code: Removed completely

---

## 2. ORIGINAL SCOPE (Days 1-3)

### Functional Requirements
| ID | Requirement | Status |
|----|-------------|--------|
| REQ-01 | Poll warehouse API every 5 minutes | Implemented |
| REQ-02 | Cache stock in memory (laptops, monitors, keyboards, mice, headsets) | Implemented |
| REQ-03 | Expose GET /api/stock endpoint for frontend | Implemented |
| REQ-04 | Error handling for API failures | Implemented |
| REQ-05 | Background polling thread | Implemented |

### Technical Architecture