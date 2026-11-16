---
inclusion: manual
---

# Claim Audit

Use this when asked for `#claim-audit`. Audit the simulation code named in the request.

1. List every claim the code makes about itself: comments, docstrings, README text, printed
   messages.
2. For each claim, find the check or test that proves it. Classify the claim as one of:
   - **Proven**: a check exists and passes.
   - **Untested**: no check exists.
   - **Contradicted**: the code behaves differently from the claim.
3. For contradicted claims, quote the line of code responsible.
4. List every declared parameter and the equation line where it is used, or mark it unused.
5. Do not change any code. Produce the report only.
