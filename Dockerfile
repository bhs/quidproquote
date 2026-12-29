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

COPY discovery/news-quotations-trial/newsdata_lib.py /app/discovery/news-quotations-trial/

# Whether new pairs wait for a person. hold: every one goes to the review queue. auto: the worker publishes the ones it
# is confident of by itself, labelled as not reviewed by a person. To turn automatic publishing back on, write auto.
ENV PUBLISH_PAIRS=hold
# Where meeting transcripts come from: granicus (the city's video host; see pairing_site/captions.py) or off.
# The maintainer chose granicus on 2026-12-28, knowing that its robots.txt asks unnamed programs to stay away.
ENV MEETING_CAPTIONS=granicus
# Slow on purpose: new caption files in one run, and the seconds between two requests to anyone.
ENV WORKER_MAX_TRANSCRIPTS=8 WORKER_PAUSE_S=10
# Passages sent to the AI filter in one run, at about a hundredth of a cent each.
ENV WORKER_MAX_CANDIDATES=120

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
