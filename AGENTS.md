# Project Instructions & Agent Guidelines (MediidPrototype)

## 1. Core Operating Rules

- Protect Original Source: Do not modify, delete, or overwrite files in the original MEDIID repository. Keep all new development isolated within MediidPrototype. The original checkout and GitHub repository are read-only references.
- Autonomous Execution: Proceed independently through routine technical decisions (file structure, package selection, boilerplate setup, and standard refactoring) without pausing for confirmation.
- Blocker Handling: If blocked by missing credentials, permissions, or unavailable external services, document the exact blocker clearly and immediately continue developing unaffected components.
- Verification: Always install required dependencies, configure services, run automated tests, and fix any implementation or build errors before concluding a phase.

## 2. Development & Code Standards

- Inspect existing source components thoroughly before copying or adapting them to ensure all internal dependencies are resolved cleanly.
- Keep environment variables and API keys out of version control; use `.env.example` templates with placeholder values where configuration is needed.
- Ensure all demonstration data and user accounts rely strictly on synthetic, non-sensitive data.

## 3. Mandatory Phase Completion Report

At the end of every completed task or phase, provide a structured summary covering these exact nine points:

1. Components successfully reused (from the source repository).
2. Newly implemented functionality (files created and features built).
3. Completed and incomplete features (current status breakdown).
4. Actual test results (output/status of unit, integration, or build tests).
5. Actual research evaluation results (metrics, benchmarks, or validation findings, if applicable).
6. Application startup commands (exact terminal commands to run the project locally).
7. Demonstration account credentials (for synthetic test users).
8. GitHub repository URL (if created/pushed, or current Git branch/commit status).
9. Remaining limitations (known bugs, missing integrations, or documented blockers).
