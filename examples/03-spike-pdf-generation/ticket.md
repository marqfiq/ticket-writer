# Investigate moving PDF export off the API servers

<!-- ticket-writer: type=spike -->
## Question
Can retro PDF exports run in a background job instead of inside the API request, without making exports feel slower to users?

## Why
Large PDF exports hold an API instance for up to 40 seconds and have caused two latency alerts this month. The team needs to decide in sprint planning on Dec 16 whether to move exports to a job queue next sprint or keep scaling the API instead. The engineering lead makes that call.

## Timebox
2 days. Stop and report at the timebox even if the answer is partial.

## Approach
- Measure current export time for the 10 largest retros in staging.
- Prototype one export path using Cloud Tasks with a "your export is ready" notification.
- Compare against simply raising the API timeout and memory for the export route.

## Deliverable
A one-page recommendation in `docs/decisions/` with the measurements, the prototype branch link, the trade-offs of each option, and a go or no-go on the job queue. Post the link in the ticket before sprint planning.

## Out of scope
- Building the production version of either option
- Changing the PDF layout or library

## Open questions
- [non-blocking] Is an emailed download link acceptable to users, or must the file appear in the browser? The spike should note what each option allows.
