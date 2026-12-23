# Statistical discussion

Only the statistics form sends a chat request, on explicit submission. Configure GEMINI_API_KEY, GEMINI_MODEL and GEMINI_ENABLED=true in the private root .env. Restart Python after changes. GEMINI_REAL_DATA_APPROVED defaults to false. Leave it false unless the institution authorizes external processing. Never enter identifying information.

The analysis response carries a signed token bound to the teacher, database, class revision, student, selected exam numbers and expiration. The chat endpoint verifies this context and rebuilds those facts from the database. It rejects mismatched IDs or stale selections. No class roster, contact information or grades belonging to other students enter the prompt. Questions are screened for relevance, instruction overrides and obvious identifiers. Filters cannot guarantee complete redaction or perfect topic classification.

The model can discuss qualitative patterns and select references. Python supplies cited values. The response validator screens unsupported numbers, unknown evidence keys and inappropriate judgments. A provider error, invalid response or quota failure leaves the statistics available. The model has no tools to change records. Redacted recent questions and token counts are stored for scoped follow-ups. Review provider and local retention policies before institutional use.
