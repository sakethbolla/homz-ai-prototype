# =============================================================================
# Lambda-compatible Dockerfile
#
# Teaching: AWS Lambda can run Docker images directly. We use the official
# AWS Lambda Python base image which includes the Lambda Runtime Interface.
#
# This same Dockerfile works TWO ways:
# 1. On Lambda: AWS invokes the CMD handler (main.handler via Mangum)
# 2. Locally with docker-compose: override CMD to run uvicorn instead
# =============================================================================

# AWS Lambda base image for Python 3.12
FROM public.ecr.aws/lambda/python:3.12

# Copy and install dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code into Lambda's task root
COPY . ${LAMBDA_TASK_ROOT}

# Lambda calls this handler: main.py → handler = Mangum(app)
CMD ["main.handler"]
