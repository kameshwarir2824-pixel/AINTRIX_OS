# Secrets and environments

Local and CI use synthetic entities and disposable credentials. Staging and production require separate secrets, identity providers or realms, DBs, queues, files and network boundaries. Use environment-specific secret injection and rotate credentials on suspected exposure. Keep secrets out of Git, build args, artifacts, stack traces and telemetry.

Expose only reviewed proxy ingress. Require MFA for privileged access, restricted admin access and separate named identities. Back up database, private files and necessary configuration with encryption and independent storage access. Restore into an isolated target and validate integrity and authorized access. Assign recovery objectives and on-call responsibilities before production. Run staged migrations with backup and rollback or forward-repair steps.
