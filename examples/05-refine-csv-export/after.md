# Add CSV export to each report on the reports page

<!-- ticket-writer: type=feature -->
## Why
Users want to export their data to CSV so they can analyze retro trends in spreadsheets and share them with people who don't use Huddle. Today only action items can be exported, from a different page.

## What
Each of the four reports on the reports page (Participation, Action items, Sentiment, Retro history) gets an "Export CSV" button that downloads the data currently shown, respecting the active filters.

## Decisions
| Decision | Choice | Source |
|---|---|---|
| Which reports export | All four, one CSV per report | requester |
| Who can export | Anyone who can see the report | requester |
| How files are generated | In the browser, like the existing action item export | requester |
| Row limit | Up to 100,000 rows; above that, show a message suggesting a narrower date range | requester |
| Filters | Export respects the date range and team filters currently applied | assumed |
| Date format in files | ISO 8601 (`2026-12-09`) | assumed |

## Acceptance criteria
- [ ] Each of the four reports shows an "Export CSV" button to anyone who can view the report
- [ ] Clicking it downloads a file named `<report>-<team>-<YYYY-MM-DD>.csv` containing exactly the rows and columns shown, with the active filters applied
- [ ] A report with no rows downloads a CSV with headers only
- [ ] A report over 100,000 rows does not download and shows "This export is too large. Narrow the date range and try again."
- [ ] Exporting 48,000 rows completes in under 5 seconds on a 2020-era laptop in Chrome
- [ ] The existing action item export on the actions page keeps working unchanged

## Out of scope
- Server-side generation and emailed links (considered and rejected for now)
- A combined export of all reports in one file (considered and rejected)
- Excel or Google Sheets formats

## Implementation notes
- `web/src/features/actions/exportActions.ts`: existing in-browser CSV export. Extract its CSV builder into a shared helper rather than writing a second one.
- `web/src/features/reports/ReportsPage.tsx`: renders the four reports; each report component already receives its filtered rows.

## Test plan
- Unit tests for the shared CSV helper: escaping commas, quotes and newlines; empty input.
- Manual check of each report with filters applied.
- Performance check with the 48k-row staging team.
- Regression: action item export.

## Notes for the implementer
> If you hit a product decision this ticket doesn't cover, don't choose silently. Ask in the ticket, or make the call and record it with your reasoning in the PR description.
