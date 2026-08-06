import random
import string

from app.models import Asset


def generate_unique_code(max_retries=1000):
    for _ in range(max_retries):
        code = "FA-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=8))
        if not Asset.query.filter_by(codigo_interno=code).first():
            return code
    raise RuntimeError(f"Could not generate unique code after {max_retries} attempts")
