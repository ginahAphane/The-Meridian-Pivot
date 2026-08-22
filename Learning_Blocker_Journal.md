# PLP Meridian Pivot Journal
APHANE GINAH (Group 92)
TOOL: Webhook(Flask)

### DAY 1: EXPLORATION

Goal:
 Build a warehouse stock poller that fetches /api/warehouse/stock every 5 minutes, caches it in memory, and exposes it via GET /api/stock endpoint for frontend. Learn to integrate external API with caching and background jobs.
What I tried: 
I tried to build a webhook + message queue mini-prototype for Solstice Events badge printing pivot. I started with Flask to create a /webhook/printer-callback endpoint and a simulated vendor queue
Resources used:
  Flask official docs (https://flask.palletsprojects.com/en/stable/), YouTube - Flask webhooks tutorial, StackOverflow for threading in Flask
Errors/Blockers: 
 SyntaxError --name-- — I typed dash instead of underscore Terminal stuck.  not breaking but confusing. The file name contains a space ('Warehouse poll.py'). The terminal interprets space as separator between arguments, so it tries to open only 'Warehouse' file which does not exist.
How I solved it:
 Changed --name-- to __name__ == '__main__' , restarted terminal Ignored favicon, focused on actual endpoints. Renamed file to 'Warehouse_poll.py'
Time spent:
 Planned 2h, Actual 5h — debugging took longer than coding
Confidence 1-10:
  7/10 I understand webhooks now but still need practice with async

### DAY 2: MINI-PROTOTYPE

What I built : 
 A Flask app with 3 attendees (ATT001, ATT002, ATT003), a print_queue list as message queue, /scan publishes job with job_id, /webhook/printer-callback receives async confirmation, and duplicate protection.
What worked: 
Queue publishing, webhook callback after 3s delay, status polling, duplicate check blocked second scan of same badge.
What broke: 
  Initially scan returned checked_in immediately — fixed to return pending and wait for webhook. Also fixed out-of-order callbacks by matching job_id.
GitHub: https://github.com/ginahAphane/The-Meridian-Pivot

### DAY 3: PIVOT & REFLECTION

What I learned:
 True refactoring means removing old synchronous requests.post() wait and replacing with event-driven flow. Async is harder but prevents wasted polling. Learned idempotency with job_id is critical for webhooks.
Scope Delta:

Dropped: Synchronous REST call to badge printer + waiting loop, immediate checked_in update

Modified: /scan now publishes to queue and returns pending, frontend polls /status/<id> until webhook

Added: print_queue, job_id , /webhook/printer-callback, vendor_simulator thread, duplicate + out-of-order handling

Architectural Integrity: Preserved duplicate protection even though async — old business rule not broken by new architecture

Final thoughts:  Pivot taught me autonomy. Day 1-2 I had to solve errors without help. Day  4 constraint (no deadline extension) forced real refactor, not cosmetic change. I removed obsolete polling code visibly to meet non-negotiable rule. Solo assignment showed me I can handle mid-sprint change.