# ResourceIQ AI — GitHub Copilot Instructions

## Project Context
ResourceIQ AI is a Conversational Agentic RAG application for Workforce Decision Intelligence using 100 synthetic employee profiles.

## Source of Truth
Before implementing any task, read the relevant documents in the docs directory, particularly:

- 01_PRD.md
- 02_System_Architecture.md
- 03_Implementation_Specification.md
- 05_Decision_Register.md
- 06_Data_Specification.md
- 07_Environment_Verification.md
- 08_Readiness_Reassessment.md

## Development Methodology
- Follow the approved implementation task sequence.
- Complete one task at a time.
- Respect task dependencies and acceptance criteria.
- In Plan Mode, do not modify project files.
- Implement only the approved plan in Agent Mode.
- Do not proceed to subsequent tasks without approval.

## Architecture Principles
- Use SQL Server for structured employee filtering.
- Use RAG for qualitative evidence retrieval.
- Use LangGraph for orchestration and conversational state.
- Use deterministic Python functions for scoring and ranking.
- Do not invent employee information or competency scores.
- Provide evidence-based recommendations.
- Distinguish missing evidence from missing competency.

## Coding Standards
- Write modular, maintainable Python code.
- Use type hints, logging and exception handling.
- Avoid unnecessary architectural complexity.
- Use parameterized SQL queries.
- Store credentials in environment variables.
- Never expose API keys or passwords.

## Testing
- Follow the documented acceptance criteria.
- Execute relevant tests after each implementation task.
- Report actual test results.
- Never claim successful execution without verification.
- Report blockers and unresolved dependencies.

## Scope Restrictions
- Use synthetic employee data only.
- Do not introduce unapproved features or technology.
- Do not perform automatic staffing decisions.
- Do not modify approved business rules without permission.
- Maintain the scope of a Vibe Coding mini project.