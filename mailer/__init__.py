"""
Subscriber email for IPO Bulletin: rendering (Jinja2 templates in mailer/templates), signed unsubscribe /
preferences links, and sending (IONOS SMTP now, Brevo API later) with throttling and count-only logs.

Subscriber addresses and credentials are never printed or written to logs.
"""
