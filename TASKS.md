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

## Day 1 (Tue 15 Dec 2026) — Foundation and backend APIs

### Foundation

- [x] T1. Confirm MVP requirements and acceptance criteria.
- [x] T2. Finalize README, task tracker and architecture notes.
- [x] T3. Initialize Git and create the GitHub repository.
- [x] T4. Scaffold React + Vite + Tailwind frontend.
- [x] T5. Scaffold Django + Django REST Framework backend.
- [x] T6. Configure PostgreSQL and environment variables.
- [x] T7. Verify frontend and backend start successfully and can connect to the database.

### Backend APIs

- [x] T8. Design and review the database schema.
- [x] T9. Implement registration, login and authentication.
- [x] T10. Implement expense create/list/retrieve/update/delete APIs.
- [x] T11. Implement categories and sensible validation.
- [x] T12. Enforce per-user data ownership on every relevant endpoint.
- [x] T13. Test API success cases, validation errors and unauthorized access.

**Day 1 exit criteria:** clean repository, documented architecture, frontend and backend start locally, database connection verified, and an authenticated user can manage only their own expenses through tested APIs.

## Day 2 (Wed 16 Dec 2026) — Frontend

- [x] T14. Build the application shell and navigation.
- [x] T15. Build login and registration screens.
- [x] T16. Build expense list and add/edit expense forms.
- [x] T17. Connect frontend services to backend APIs.
- [ ] T18. Test the complete login-to-expense workflow.

**Day 2 exit criteria:** user can sign in and manage expenses through the UI.

## Day 3 (Thu 17 Dec 2026) — Analytics, budgets and anomaly model

### Analytics and budgets

- [x] T19. Implement monthly spending summary endpoint.
- [x] T20. Implement category-wise spending endpoint.
- [x] T21. Implement monthly category budgets.
- [ ] T22. Build dashboard summary cards and charts.
- [ ] T23. Test analytics against known sample transactions.

### Machine learning

- [ ] T24. Define the anomaly-detection problem and prediction-time features.
- [ ] T25. Prepare a representative dataset (synthetic data may be used for the first experiment).
- [ ] T26. Perform exploratory data analysis and document findings.
- [ ] T27. Build preprocessing and feature transformation pipeline.
- [ ] T28. Train an Isolation Forest baseline.
- [ ] T29. Evaluate results, inspect false positives and document limitations.
- [ ] T30. Save the model and preprocessing pipeline.

**Day 3 exit criteria:** dashboard numbers match the underlying transactions and budget calculations, and a reproducible model pipeline exists with documented evaluation. Do not claim fraud detection.

## Day 4 (Fri 18 Dec 2026) — ML integration and delivery

### ML integration

- [ ] T31. Define the backend contract for anomaly predictions.
- [ ] T32. Integrate model inference with the backend.
- [ ] T33. Store or return anomaly flags and scores safely.
- [ ] T34. Display flagged transactions in the frontend.
- [ ] T35. Test ordinary, unusual, missing and edge-case inputs.
- [ ] T36. Verify model failures do not break ordinary expense management.

### Delivery

- [ ] T37. Polish responsive UI and loading/error/empty states.
- [ ] T38. Review authentication, authorization, input validation and secret handling.
- [ ] T39. Run end-to-end regression tests.
- [ ] T40. Deploy frontend, backend and database.
- [ ] T41. Update README with verified setup and deployment instructions.
- [ ] T42. Add screenshots and a concise project description.
- [ ] T43. Tag the MVP release.

**Day 4 exit criteria:** an expense can be assessed and a flagged result is visible to its owner; deployed, documented MVP with a reproducible demo.

## Change log

Record significant scope or architecture changes here, including why they were made.

- 2026-12-15: Delivery timeline compressed from seven days to four to meet the MVP deadline. All tasks (T1–T43), the stack and the architecture are unchanged; the former Days 1–2, 3, 4–5 and 6–7 are now Days 1, 2, 3 and 4.
- 2026-12-15: Calendar dates assigned to the four-day plan: Day 1 Tue 15 Dec, Day 2 Wed 16 Dec, Day 3 Thu 17 Dec, Day 4 Fri 18 Dec 2026.
