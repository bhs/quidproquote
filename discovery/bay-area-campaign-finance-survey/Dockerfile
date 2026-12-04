FROM python:3.12-slim
WORKDIR /app
COPY registry.py survey_lib.py survey.py ./
COPY tests ./tests
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
CMD ["python", "survey.py"]
