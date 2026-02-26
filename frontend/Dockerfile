# Teaching: Multi-stage build — uses one image to build, another to serve.
# This keeps the final image small (no node_modules or build tools).

# Stage 1: Build
FROM node:20-slim AS build
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
RUN npm run build

# Stage 2: Serve with a lightweight static file server
# Teaching: 'serve' is a simple static file server by Vercel.
# In production you'd use Nginx or CloudFront, but 'serve' works for demos.
FROM node:20-slim
RUN npm install -g serve
COPY --from=build /app/dist /app/dist
EXPOSE 3000
CMD ["serve", "-s", "/app/dist", "-l", "3000"]
