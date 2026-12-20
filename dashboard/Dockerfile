# Dashboard image (Next.js standalone server).
# Three build stages (deps -> build -> runner). Only the traced standalone output and the
# static assets reach the final image: no node_modules, no source, no dev dependencies.

FROM node:22-alpine AS base
ENV NEXT_TELEMETRY_DISABLED=1

# ---------- deps: install node_modules (cached until the lockfile changes) ----------
FROM base AS deps
WORKDIR /app
RUN --mount=type=cache,target=/root/.npm \
    --mount=type=bind,source=package.json,target=package.json \
    --mount=type=bind,source=package-lock.json,target=package-lock.json \
    npm ci --no-audit --no-fund

# ---------- build ----------
FROM base AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY package.json tsconfig.json next.config.ts postcss.config.mjs ./
COPY src ./src

# Placeholders only so the build can import the Supabase client module.
# Real values are read at runtime (pages render on demand).
ENV SUPABASE_URL=http://build-placeholder \
    SUPABASE_ANON_KEY=build-placeholder

RUN --mount=type=cache,target=/app/.next/cache \
    npm run build

# ---------- runner ----------
FROM base AS runner
WORKDIR /app
ENV NODE_ENV=production \
    PORT=3000 \
    HOSTNAME=0.0.0.0

COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static

USER node
EXPOSE 3000
CMD ["node", "server.js"]
