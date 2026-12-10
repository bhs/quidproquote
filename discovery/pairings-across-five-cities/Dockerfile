# The application's own image with the campaign finance survey and the five-city pairings added, so both run in the same test stack.
# Build from the repository root: docker build -f discovery/pairings-across-five-cities/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=8080
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# The discovery libraries the site reuses, and the survey data the seed and the worker start from.
COPY discovery/official-funding-map/fmap_lib.py discovery/official-funding-map/pairing_cards.py \
     discovery/official-funding-map/collect.py discovery/official-funding-map/build_map.py \
     discovery/official-funding-map/picks.json /app/discovery/official-funding-map/
COPY discovery/official-funding-map/data /app/discovery/official-funding-map/data
COPY discovery/funder-first-pairings/ff_lib.py discovery/funder-first-pairings/legistar.py /app/discovery/funder-first-pairings/
COPY discovery/funder-first-pairings/data/subjects.json discovery/funder-first-pairings/data/reviews.json /app/discovery/funder-first-pairings/data/
COPY discovery/matching-methods-comparison/judge.py discovery/matching-methods-comparison/trial_lib.py /app/discovery/matching-methods-comparison/

# The Bay Area campaign finance survey (a one-off research run) and its tests.
COPY discovery/bay-area-campaign-finance-survey /app/discovery/bay-area-campaign-finance-survey

# The five-city pairings (a one-off research run that reuses the survey's fetchers) and its tests.
COPY discovery/pairings-across-five-cities /app/discovery/pairings-across-five-cities

COPY pairing_site ./pairing_site
COPY tests ./tests
COPY start.sh ./start.sh

# The site and the worker keep everything in one SQLite file under /data. The container starts as root only so
# that start.sh can hand an attached disk mounted there to the app user, then runs everything as that user.
RUN useradd --create-home app && mkdir -p /data && chown -R app /app /data
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=6 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%s/' % os.environ.get('PORT','8080'), headers={'User-Agent': 'healthcheck'}), timeout=4)"
CMD ["./start.sh"]
