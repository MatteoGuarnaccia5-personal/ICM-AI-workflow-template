# Review checklist

A change passes when every item holds. Items marked **blocking** fail the review.

- **blocking**: every acceptance criterion in the issue is met
- **blocking**: new logic has tests; no test was deleted, skipped or weakened
- **blocking**: no secrets, credentials, `.env` contents or debug output
- **blocking**: no input validation, error handling or security check removed
- **blocking**: no changes unrelated to the issue
- minor: names and structure follow `coding.md`
- minor: public behaviour changes are reflected in docs/README
