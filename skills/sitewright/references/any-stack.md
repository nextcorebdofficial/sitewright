# Any language, any stack, any DevOps tool

The defaults in `stack-advisor.md` are suggestions, not limits. Work in whatever the user or the codebase uses.

## Working in an unfamiliar stack

1. Detect it from manifests and lock files (`package.json`, `composer.json`, `requirements.txt` or `pyproject.toml`, `Gemfile`, `go.mod`, `Cargo.toml`, `pom.xml` or `build.gradle`, `*.csproj`, `mix.exs`, `pubspec.yaml`) and from CI and container files.
2. Read the official documentation for the installed version. Do not carry habits or APIs over from another framework or version.
3. Use the ecosystem's own tools for packages, formatting, linting, testing, migrations and builds.
4. Follow the codebase's conventions over personal preference.
5. Prove the loop first: install, run, one change, one test.
6. Say when your knowledge of a tool is thin, and verify more.

## Map of common choices (not exhaustive)

| Area | Examples |
|---|---|
| Languages | JavaScript, TypeScript, Python, PHP, Ruby, Java, Kotlin, C#, Go, Rust, Elixir, Dart, Swift |
| Frontend | HTML/CSS, React, Next.js, Vue, Nuxt, Svelte, SvelteKit, Angular, Solid, Astro, Remix, HTMX |
| Backend | Node (Express, Fastify, NestJS, Hono), Django, Flask, FastAPI, Laravel, Symfony, Rails, Spring Boot, ASP.NET Core, Gin, Axum, Phoenix |
| CMS and commerce | WordPress, WooCommerce, Shopify, Payload, Strapi, Sanity, Directus, Medusa, Odoo |
| Data | PostgreSQL, MySQL, MariaDB, SQLite, SQL Server, MongoDB, Redis, Elasticsearch, Meilisearch, vector stores |
| Mobile | PWA, React Native, Flutter, Swift, Kotlin |
| API styles | REST, GraphQL, gRPC, tRPC, webhooks, WebSockets, queues |
| Containers and orchestration | Docker, Compose, Podman, Kubernetes, Helm |
| Infrastructure as code | Terraform, OpenTofu, Pulumi, Ansible, CloudFormation |
| CI/CD | GitHub Actions, GitLab CI, Jenkins, CircleCI, Azure Pipelines, Argo CD |
| Cloud and hosting | AWS, Google Cloud, Azure, Cloudflare, Vercel, Netlify, DigitalOcean, Hetzner, any Linux VPS, shared hosting |
| Web servers | Nginx, Apache, Caddy, IIS |
| Observability | OpenTelemetry, Prometheus, Grafana, Sentry, log services |

## Choosing when the user has no preference

Weigh who maintains it, hiring and community, maturity, hosting cost and the real requirement. Popular and boring usually wins. Add Kubernetes, microservices or a second language only for a stated need.

## Infrastructure safety

Show the plan or diff before applying infrastructure changes. Never run destroy, delete or force commands against live resources without a clear yes naming the target. Keep state files and credentials out of the repository.
