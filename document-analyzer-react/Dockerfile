# # Build Stage
# Use an official Node runtime as a parent image
FROM node:22-alpine AS react-build

# Create a non-privileged user and group
RUN addgroup -S reactgroup && adduser -S reactuser -G reactgroup

# Set the working directory inside the container
COPY /DocPilotFE /app/DocPilotFE
WORKDIR /app/DocPilotFE

# Install dependencies
RUN npm ci
RUN npm ls --depth=0

# Replace the original file with the patched version
COPY /DocPilotFE/patches/pdfium-runner.js /app/DocPilotFE/node_modules/@syncfusion/ej2-pdfviewer/src/pdfviewer/pdfium/pdfium-runner.js

# Build the app for production
RUN npm run build


# # Run Stage
FROM node:22-alpine

# Create a non-privileged user and group
RUN addgroup -S reactgroup && adduser -S reactuser -G reactgroup

# Install 'serve' globally to serve the production build
COPY --from=react-build /app/DocPilotFE/dist /app/dist
WORKDIR /app

# Install 'serve' globally to serve the production build
RUN npm install -g serve

# Change ownership of /app directory to non-root user
RUN chown -R reactuser:reactgroup /app

# Expose the port the app will run on
EXPOSE 3000

# Switch to the non-privileged user
USER reactuser

# At container runtime, generate the env.js file with Azure's runtime environment variables and serve the app
CMD ["sh", "-c", "echo 'window._env_ = { VITE_API_URL: \"'$VITE_API_URL'\", VITE_WS_URL: \"'$VITE_WS_URL'\", VITE_SSO_CLIENT_ID: \"'$VITE_SSO_CLIENT_ID'\", VITE_SSO_SUBDOMAIN: \"'$VITE_SSO_SUBDOMAIN'\", VITE_SSO_REDIRECT_URI: \"'$VITE_SSO_REDIRECT_URI'\", VITE_SYNCFUSION_LICENSE: \"'$VITE_SYNCFUSION_LICENSE'\"};' > ./dist/env.js && serve -s dist -l 3000"]
