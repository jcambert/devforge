ARG NODE_VERSION=22-bookworm
FROM node:${NODE_VERSION}
WORKDIR /app
COPY --chown=node:node portal/server.mjs portal/index.html portal/style.css portal/app.js /app/
USER node
EXPOSE 3000
CMD ["node", "/app/server.mjs"]
