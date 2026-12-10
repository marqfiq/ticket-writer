### Describe the bug

Exporting a large retro to PDF returns a 500 error and no file downloads.

### Steps to reproduce

1. Open a retro with more than 5,000 cards
2. Click Export, then PDF
3. Wait about 30 seconds

### Expected behavior

A PDF downloads.

### Actual behavior

The spinner disappears and the browser console shows `POST /api/export/pdf 500`.

### Environment

_No response_
