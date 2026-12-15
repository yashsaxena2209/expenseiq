# ExpenseIQ — Development Tasks

Use this file as the source of truth for task status. Change `[ ]` to `[x]` only after the task has been implemented and verified.

## Working agreement for AI-assisted development

For each task, the AI coding assistant must:

1. Inspect the current repository and relevant files first.
2. Summarize its understanding and propose a small implementation plan.
3. List the files it expects to create or modify.
4. Wait for approval if the task changes architecture, dependencies, database design or security behavior.
5. Implement only the approved task.
6. Explain important changes and commands to run.
7. Report tests run, results, and anything not verified.

The developer reviews the diff, runs the application/tests, and commits only working changes.

## Day 1 — Foundation

- [ ] T1. Confirm MVP requirements and acceptance criteria.
- [ ] T2. Finalize README, task tracker and architecture notes.
- [ ] T3. Initialize Git and create the GitHub repository.
- [ ] T4. Scaffold React + Vite + Tailwind frontend.
- [ ] T5. Scaffold Django + Django REST Framework backend.
- [ ] T6. Configure PostgreSQL and environment variables.
- [ ] T7. Verify frontend and backend start successfully and can connect to the database.

**Day 1 exit criteria:** clean repository, documented architecture, frontend and backend start locally, database connection verified.

## Day 2 — Backend

- [ ] T8. Design and review the database schema.
- [ ] T9. Implement registration, login and authentication.
- [ ] T10. Implement expense create/list/retrieve/update/delete APIs.
- [ ] T11. Implement categories and sensible validation.
- [ ] T12. Enforce per-user data ownership on every relevant endpoint.
- [ ] T13. Test API success cases, validation errors and unauthorized access.

**Day 2 exit criteria:** authenticated user can manage only their own expenses through tested APIs.

## Day 3 — Frontend

- [ ] T14. Build the application shell and navigation.
- [ ] T15. Build login and registration screens.
- [ ] T16. Build expense list and add/edit expense forms.
- [ ] T17. Connect frontend services to backend APIs.
- [ ] T18. Test the complete login-to-expense workflow.

**Day 3 exit criteria:** user can sign in and manage expenses through the UI.

## Day 4 — Analytics and budgets

- [ ] T19. Implement monthly spending summary endpoint.
- [ ] T20. Implement category-wise spending endpoint.
- [ ] T21. Implement monthly category budgets.
- [ ] T22. Build dashboard summary cards and charts.
- [ ] T23. Test analytics against known sample transactions.

**Day 4 exit criteria:** dashboard numbers match the underlying transactions and budget calculations.

## Day 5 — Machine learning

- [ ] T24. Define the anomaly-detection problem and prediction-time features.
- [ ] T25. Prepare a representative dataset (synthetic data may be used for the first experiment).
- [ ] T26. Perform exploratory data analysis and document findings.
- [ ] T27. Build preprocessing and feature transformation pipeline.
- [ ] T28. Train an Isolation Forest baseline.
- [ ] T29. Evaluate results, inspect false positives and document limitations.
- [ ] T30. Save the model and preprocessing pipeline.

**Day 5 exit criteria:** reproducible model pipeline with documented evaluation. Do not claim fraud detection.

## Day 6 — ML integration

- [ ] T31. Define the backend contract for anomaly predictions.
- [ ] T32. Integrate model inference with the backend.
- [ ] T33. Store or return anomaly flags and scores safely.
- [ ] T34. Display flagged transactions in the frontend.
- [ ] T35. Test ordinary, unusual, missing and edge-case inputs.
- [ ] T36. Verify model failures do not break ordinary expense management.

**Day 6 exit criteria:** an expense can be assessed and a flagged result is visible to its owner.

## Day 7 — Delivery

- [ ] T37. Polish responsive UI and loading/error/empty states.
- [ ] T38. Review authentication, authorization, input validation and secret handling.
- [ ] T39. Run end-to-end regression tests.
- [ ] T40. Deploy frontend, backend and database.
- [ ] T41. Update README with verified setup and deployment instructions.
- [ ] T42. Add screenshots and a concise project description.
- [ ] T43. Tag the MVP release.

**Day 7 exit criteria:** deployed, documented MVP with a reproducible demo.

## Change log

Record significant scope or architecture changes here, including why they were made.
