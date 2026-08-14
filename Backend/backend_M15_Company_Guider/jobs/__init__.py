"""Offline jobs.

Nothing in here runs on a request path. §11 budgets one cached talking-points
call per company rather than one per student, and §6.8's fetch service is rate
limited to one request per domain per ten seconds — neither belongs anywhere a
page load can wait on it.
"""
