set positional-arguments

[private]
default:
    @just --list

# Start Hugo's live-reloading server (use -D to include drafts)
dev *args:
    hugo server "$@"

_render:
    hugo --minify

# Build the production site and search index in public/
build: _render
    npx -y pagefind --site public

# Build and serve the production site locally with search
preview: _render
    npx -y pagefind --site public --serve

# Run the site checks (optionally pass a directory to keep the build)
check *args:
    ./scripts/check-site.sh "$@"

# Check external links in a fresh or existing build
check-external-links *args:
    ./scripts/check-external-links.py "$@"

# Report SEO baseline metrics from a fresh build
seo-audit:
    #!/usr/bin/env bash
    set -euo pipefail
    destination=$(mktemp -d)
    trap 'rm -rf "$destination"' EXIT
    hugo --minify --destination "$destination"
    ./scripts/seo-audit.sh "$destination"

# Refresh data/projects.json from GitHub
refresh-projects:
    python3 scripts/refresh-projects.py
