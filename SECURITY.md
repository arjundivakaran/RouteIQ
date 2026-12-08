# Security and privacy

RouteIQ is designed for local experimental use. Both example servers bind to loopback. Assets come from an explicit allowlist. Route bodies are capped at 32 KiB, and the engine limits accepted search labels per objective. Route inputs and responses are neither persisted by the application nor transmitted to third-party services. Request URLs may appear in normal server logs, including location search terms.

Before public hosting, add a deployment-specific request rate and concurrency policy, TLS, logging controls, dependency monitoring and review of geographically sensitive data. Treat third-party and local data overlays as trusted research artifacts until a separate ingestion threat model is implemented.

For private vulnerability reporting, use the repository owner's contact method or GitHub private vulnerability reporting once the owner enables it. Avoid including private journeys or credentials in public reports.
