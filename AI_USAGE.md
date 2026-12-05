# AI Usage

This document covers all use of AI in the Indigenous Crafts project since Milestone 1 (4 October 2026), up to the pre-release v0.9 on 4 December 2026. It states which tool was used, for which tasks, how much I relied on it, and how I checked and changed its output, first by area and then for every artifact of the project.

**Not all of the code was generated with AI.** By my own estimate, I wrote about 60% of the application code myself, and about 40% was drafted with AI assistance under my direction. AI was used most for documents and reports, and least for the decisions that shape the system.

## Summary for the report

I used one AI tool, Claude Code (Anthropic's Claude, working in the repository from VS Code), for three kinds of work: code generation, document generation, and report generation. Code is mixed by area: overall I wrote about 60% of the application code myself, and about 40% was drafted with AI from tasks I specified. Documents and reports (the SRS, the use cases with their UML diagrams, the design documents, the test plan and results, the installation and user documentation, the API usage scenarios, the milestone review, the individual contributions, and the final report) were drafted with AI from the code, the tests, and the issue history, then reviewed, corrected, and approved by me. In every case I set the task and its details and limits, made the decisions, and checked the output: every change went through a pull request that I reviewed and that had to pass 870 automated tests, and documents were checked against the code, the tests, and the live site. These checks caught several AI mistakes, listed under Limitations below. The interviews, the questionnaire, the user tests, and all decisions on scope and priorities were done by me without AI. Before Milestone 1, the research for the document analysis also used Claude, ChatGPT, and Gemini (NotebookLM), with each tool's answers cross-checked against another.

## Tool

| | |
|---|---|
| **Tool** | Claude Code: Anthropic's Claude models, used from VS Code with access to the repository, the terminal, and the GitHub command line |
| **Other AI tools since Milestone 1** | None (no ChatGPT, GitHub Copilot, or other assistants) |
| **Period** | 4 October to 4 December 2026 |
| **Before Milestone 1** | For the document analysis of existing craft resources (issue #6, 1 October 2026), Claude, ChatGPT, and Gemini (NotebookLM) were used to find sources and answer research questions; each tool's answers were checked against another tool's, and the findings were written up by me |

## How I worked with AI

**I set the task and its details.** Every piece of work started from a GitHub issue that I wrote, with acceptance criteria and an estimate. When I asked the AI to work on it, I gave the details: what to build or write, the design decisions it had to follow (for example the module boundaries, the response envelope, and the data model), and my conventions (short commit messages starting with add, fix, or update; plain wording in documents).

**I set the limits.** The AI did not decide requirements, scope, priorities, or the status of a requirement; I did. It did not merge anything on its own terms: every change went through a pull request on a protected main branch, and I decided whether to merge. Deployment secrets are kept in the Render and GitHub settings, not in the repository the AI worked in. Facts the AI could not know, such as the user test outcomes, the course deadlines, and which tools I used, came from me, and it was told not to invent them.

**I checked everything.** I read every change before it was merged. Code had to pass the backend, frontend, and end-to-end tests in CI, and I tried features in the running application. Documents were checked against the code, the test results, GitHub, and the live site, and the installation steps were run from a fresh clone. When a check failed, the AI's output was corrected before it was accepted.

## Use by area

| Area | What the AI did | Reliance | How I checked and changed it |
|---|---|---|---|
| Application code (backend and frontend) | Drafted parts of features from my task descriptions, boilerplate, refactoring, fixes, and data migrations; explained errors while debugging | Medium. Mixed by area: about 60% of the code is mine, about 40% AI-assisted (my estimate) | Reviewed every diff, changed it where needed, ran the tests locally and in CI, and tried the feature in the application |
| Tests | Drafted tests for the cases I listed, including the tests that send every documented API example to the API | Medium | Checked that each test checks the right behaviour; regression tests were checked to fail without their fix |
| CI/CD and Docker | Drafted the verbose test reports with coverage in CI and the fix to the Docker JWT key length | Medium | Ran the pipeline on a pull request and read the reports it produced |
| Requirements (SRS v1.0 and v2.0) | Drafted the changelogs against Milestone 1 and the MVP and the updated requirement text from the code and the issue history | High for the text, none for the decisions | I decided the priorities, which features are Won't in this release, and each status; checked each statement against the code |
| Design documents | Compared the architecture documents with the code and drafted the corrections; exported them as PDFs | High for the text | Approved each change; the comparison itself found stale and wrong statements |
| API documentation | Drafted the example requests and responses in the OpenAPI schema, and the three usage scenarios with cURL | High | The schema examples are tested against the API on every change; the scenario responses were captured from a running stack, not written by hand |
| Test plan and results | Drafted the document and its tables from the verbose CI reports | High for the text | The figures are read from the reports; the user test section was written only from my own account of the tests |
| Installation and user documentation | Ran the installation from a fresh clone and drafted the instructions and the updated user guide | High for the text | I checked the steps and the measured figures, and the problems the run found were fixed in the documents |
| Reports (requirement status, milestone review, final review, individual contributions, the summary in the final report) | Drafted the reports from GitHub data, the tests, and the documents | High for the text | I checked the figures against GitHub, set the plan's dates to the course deadlines, and approved each report |
| Document analysis (before Milestone 1) | Claude, ChatGPT, and Gemini (NotebookLM) found sources on UNESCO's and the V&A's records and answered research questions | Medium | Each tool's answers were cross-checked against another tool; I reviewed the sources and wrote the findings in issue #6 |
| Interviews, questionnaire, user tests, project decisions | Not used | None | Done by me: the interviews and questionnaire with people, the user test sessions, and every decision on scope and priorities |

## Use by artifact

Reliance is given on the scale **suggestion** (the AI proposed, I wrote), **partial generation** (the AI drafted part of it, I wrote or rewrote the rest), and **major generation** (the AI drafted most of it from my task and I reviewed, corrected, and approved it). The tool is Claude Code in every row where AI was used.

| Artifact | Task given to the AI | Reliance | Validation |
|---|---|---|---|
| Document analysis (issue #6, before Milestone 1) | Find sources and answer research questions on existing craft records | Suggestion (Claude, ChatGPT, and Gemini) | Each tool's answers cross-checked against another; findings written by me |
| Interviews, questionnaire, and elicitation notes | None | Not used | Done by me with the participants |
| SRS v1.0 and v2.0 (`docs/Indigenous_Crafts_SRS_v2.0.pdf`) | Draft the requirement text, the changelogs, and the traceability from the code and the issues | Major generation of the text; no AI in the decisions | I set every priority, scope decision, and status; statements checked against the code and tests |
| Use cases and user stories with UML diagrams (`docs/Indigenous_Crafts_Use_Cases_and_User_Stories_v0.1.pdf`) | Draw the use case and sequence diagrams from the use cases | Major generation | I rejected the first, too complex diagrams and had them redrawn simply; checked against the use cases |
| Backend architecture (`BACKEND_ARCHITECTURE.md` and PDF) | Compare the document with the code and draft the updates | Major generation | Checked against the models, routes, services, and settings; wrong statements found and fixed (see below) |
| Frontend architecture (`FRONTEND_ARCHITECTURE.md` and PDF) | Same as the backend document | Major generation | Checked against the routes and components |
| Backend code (`backend/`) | Draft parts of features from my task descriptions, migrations, refactoring, and fixes | Partial generation (about 40% AI-assisted overall, my estimate) | Every diff reviewed in a pull request; backend tests, ruff, import-linter, and migration checks in CI |
| Frontend code (`frontend/`) | Same as the backend code | Partial generation (same estimate) | Every diff reviewed; Vitest, ESLint, TypeScript, and Prettier in CI; features tried in the browser |
| Automated tests (backend, frontend, end-to-end) | Draft tests for the cases I listed, and regression tests for defects | Partial generation | Checked that each test checks the right behaviour; regression tests fail without their fix |
| CI/CD and Docker (`.github/workflows/ci.yml`, Dockerfiles, `docker-compose.yml`) | Draft the pipeline steps, the verbose reports, and fixes | Partial generation | Run on every pull request; the reports read after each run |
| Sample crafts (`backend/crafts/sample_data/`) | Collect real crafts, their places and dates, and freely licensed Wikimedia Commons photos with their credits | Major generation | I set what the samples must include (Turkish and Yörük crafts, a photo for each, very few unknown dates) and reviewed them; tests check that every sample has a credited photo |
| API documentation (Swagger examples and the three usage scenarios) | Draft examples and scenarios | Major generation | Examples tested on every change; scenario responses captured from a running stack |
| Test Plan and Results v3.0 | Draft the plan and tables from the verbose CI reports | Major generation of the text | Every figure is read from the reports by the build script; user test results come only from my own account |
| User and Technical Documentation v3.0 | Run the installation from a fresh clone and draft the guide | Major generation of the text | I checked the steps and figures |
| Requirement Status (wiki) | Draft the table with links to the code, tests, and live site | Major generation | Every code and test link is generated from the repository at a fixed commit, so a wrong link stops the build; statuses decided by me |
| Milestone review, final review, individual contributions, final report | Draft from GitHub data, the tests, and the documents | Major generation of the text | Figures checked against GitHub; dates set to the course deadlines; approved by me |
| Wiki pages, Deliverables page, release notes, third-party licenses list | Draft and keep the pages in step with the documents | Major generation | Links checked; the licenses read from the installed packages |
| GitHub issues, pull request descriptions, and decisions on scope | Draft issue and pull request descriptions when asked; none for the decisions | Partial generation of the text | Every scope, priority, and decision is mine; I approved each description |

## Limitations observed, and how my checks caught them

AI output often looks right while being wrong. These are real cases from this project:

- **Wrong statements in documents.** A draft of the SRS said every reporter is notified after a review; the code notifies only reporters of crafts and stories. A draft of the backend design kept saying that address search needs an account; it is public. Both were found by checking the documents against the code and its tests, and corrected.
- **Wrong figures.** A draft of the milestone review counted 33 issues at Milestone 1; GitHub shows 27. Figures are now read from GitHub or the test reports, not written from memory.
- **Damaged files.** One automated edit changed the text encoding of a source file and corrupted its characters. I caught it in the diff, and the file was restored from Git before anything was committed.
- **Instructions that did not work.** The installation steps had three errors that nobody noticed until the steps were run from a fresh clone: an install command that fails with older pip, a missing database command, and a Python release that cannot run the tests.
- **A check that could not fail.** The CI steps that keep the verbose test reports piped the output through `tee`, which hid the exit code, so a failing end-to-end test left its check green. I found it by reading the verbose report for the final documents; the jobs now fail on a failing test (D-17 in the Test Plan and Results).
- **Features described that do not exist.** A draft of the design documents said the craft page shows the history of practice status changes; the history is recorded but only shown in Django admin. Found by checking the draft against the code.
- **Too complex output.** The first UML diagrams were too detailed to read; I had them redrawn as simple diagrams.
- **No knowledge outside the repository.** The AI cannot know what happened in user tests, what the course deadlines are, or which tools I used. I provided these facts; where it had to guess, such as the first draft of the plan's dates, I replaced the guess with the real dates.

## Responsibility

I am responsible for everything in this repository and its documents. All AI output was reviewed, changed where needed, and accepted by me before it became part of the project.
