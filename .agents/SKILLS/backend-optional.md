# Optional Backend Skill Notes

## Skills

- `python-backend`
- `fastapi-microservices-development`

## Source Repos

- `anton-abyzov/specweave`
- `manutej/luxor-claude-marketplace`

## Use For

- General Python API and data-processing backend work.
- Microservice architecture only if the backend outgrows a single FastAPI service.

## VERILEARN Guidance

Start with a single modular FastAPI backend for the MVP. Do not split into microservices early.

Possible future service boundaries:

- Document parsing service.
- Reference crawler service.
- Risk scoring service.
- Review and feedback service.

Only introduce service boundaries when there is a clear operational reason, such as independent scaling, external API isolation, or long-running analysis workloads.

