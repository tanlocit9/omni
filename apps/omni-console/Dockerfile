FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb AS build
WORKDIR /workspace
COPY package.json package-lock.json ./
COPY apps/omni-console/package.json apps/omni-console/package.json
RUN npm ci --workspace apps/omni-console --include-workspace-root
COPY apps/omni-console apps/omni-console
ENV VITE_QUERY_SERVICE_URL=/api/query
RUN npm run build --workspace apps/omni-console

FROM nginxinc/nginx-unprivileged:1.28-alpine@sha256:7377697a821c131a924a7105fafbe7414db4e9fcc77a6f08f776f33f141ec3f8
COPY apps/omni-console/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /workspace/apps/omni-console/dist /usr/share/nginx/html
