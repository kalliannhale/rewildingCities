"""
canopy/api/plot_checker_config.py

settings for the plot checker: which server to ask, which routes every plot
has, and which answers mean "missing data on this machine" rather than "broken".
"""

DEFAULT_HOST = "http://127.0.0.1:8000"
TIMEOUT_SECONDS = 30

# the read routes every plot has: /plots/<plot>/<route>
PLOT_ROUTES = ("reading", "holdings", "curiosities", "receipts", "trace", "indicators")

# (route, status) -> why it isn't a failure
KNOWN_ANSWERS = {
    ("receipts", 404): "no runs yet for this plot on this machine",
    ("indicators", 409): "data declared but not on this machine",
}