"""Métriques techniques Prometheus, sans donnée métier nominative."""

from prometheus_client import Counter, Histogram

REQUESTS = Counter("http_requests_total", "Requêtes HTTP", ["method", "route", "status"])
LATENCY = Histogram("http_request_duration_seconds", "Durée des requêtes", ["method", "route"])
EVALUATIONS = Counter("scoring_evaluations_total", "Évaluations produites", ["decision"])
LOGIN_FAILURES = Counter("scoring_login_failures_total", "Échecs de connexion")
