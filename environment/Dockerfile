# Optional container description for the #11122 static benchmark site.
# NOTE: Docker was NOT available on the build machine; this file was NOT built or run there.
# All measured results in this package were produced natively on Windows 11
# (Python 3.12 + Playwright + system Chrome + Node 22), without Docker.
FROM python:3.12-slim

WORKDIR /workspace

# Copy the whole package so task/, solution/, verifier/, tools/ are all available.
COPY . /workspace

EXPOSE 8000

# Serve the reference implementation as a static site (zero external dependencies):
#   docker build -t clawhunt-11122 environment/
#   docker run --rm -p 8000:8000 clawhunt-11122
CMD ["python", "-m", "http.server", "8000", "--bind", "0.0.0.0", "--directory", "/workspace/solution/reference"]
