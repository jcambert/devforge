import os
SECRET_KEY = os.environ["PULP_SECRET_KEY"]
CONTENT_ORIGIN = os.environ["PULP_CONTENT_ORIGIN"]
ALLOWED_HOSTS = ["pulp", "localhost", "127.0.0.1", "pulp." + os.environ.get("DEVFORGE_DOMAIN", "devforge.test")]
DEBUG = False
